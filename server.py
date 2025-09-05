# create a simple flask server
from flask import Flask, render_template, request, jsonify, send_file, make_response
import json
import os
import sys
import cv2
import time
import logging
# use cors to allow cross origin resource sharing
from flask_cors import CORS, cross_origin
from Action_Recognition import *
import requests
from models import *
from Action_Recognition.poseDetection import *
import tensorflow as tf
from pydub import AudioSegment
import subprocess
import shutil

# Configure FFmpeg path
def find_ffmpeg():
    try:
        # Try to find ffmpeg in PATH
        result = subprocess.run(['where', 'ffmpeg'], capture_output=True, text=True)
        if result.returncode == 0:
            ffmpeg_path = result.stdout.strip().split('\n')[0]
            ffmpeg_dir = os.path.dirname(ffmpeg_path)
            return {
                'ffmpeg': ffmpeg_path,
                'ffprobe': os.path.join(ffmpeg_dir, 'ffprobe.exe'),
                'converter': ffmpeg_path
            }
    except Exception as e:
        logger.warning(f"Error finding FFmpeg in PATH: {str(e)}")
    
    # Fallback paths
    possible_paths = [
        r"C:\Program Files\ffmpeg\bin",
        r"C:\ffmpeg\bin",
        os.path.join(os.path.dirname(sys.executable), "ffmpeg", "bin"),
        os.path.join(os.path.dirname(sys.executable), "Scripts")
    ]
    
    for path in possible_paths:
        ffmpeg_exe = os.path.join(path, "ffmpeg.exe")
        ffprobe_exe = os.path.join(path, "ffprobe.exe")
        if os.path.exists(ffmpeg_exe) and os.path.exists(ffprobe_exe):
            return {
                'ffmpeg': ffmpeg_exe,
                'ffprobe': ffprobe_exe,
                'converter': ffmpeg_exe
            }
    
    raise FileNotFoundError("Could not find FFmpeg installation")

try:
    ffmpeg_paths = find_ffmpeg()
    AudioSegment.converter = ffmpeg_paths['converter']
    AudioSegment.ffmpeg = ffmpeg_paths['ffmpeg']
    AudioSegment.ffprobe = ffmpeg_paths['ffprobe']
    logger.info(f"FFmpeg configured successfully: {ffmpeg_paths}")
except Exception as e:
    logger.error(f"Failed to configure FFmpeg: {str(e)}")
    raise

#------------------------------------------creating backend api---------------------------------------------

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configure CORS with specific settings
CORS(app, 
     resources={
         r"/*": {
             "origins": ["http://localhost:3000"],
             "methods": ["GET", "POST", "OPTIONS"],
             "allow_headers": ["Content-Type", "Authorization", "Accept", "Origin"],
             "supports_credentials": True,
             "expose_headers": ["Content-Type", "Content-Length"]
         }
     })

# Ensure directories exist
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'output'
for folder in [UPLOAD_FOLDER, OUTPUT_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,Accept,Origin')
    response.headers.add('Access-Control-Allow-Methods', 'GET,POST,OPTIONS')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    response.headers.add('Access-Control-Expose-Headers', 'Content-Type,Content-Length')
    return response

@app.route('/', methods=['GET', 'OPTIONS'])
@cross_origin(origins=['http://localhost:3000'], supports_credentials=True)
def health_check():
    if request.method == 'OPTIONS':
        return handle_preflight()
    return jsonify({'status': 'healthy'})

@app.route('/upload', methods=['POST', 'OPTIONS'])
@cross_origin(origins=['http://localhost:3000'], supports_credentials=True)
def index():
    if request.method == 'OPTIONS':
        return handle_preflight()

    try:
        logger.info("Processing POST request")
        if 'video' not in request.files:
            logger.error("No video file in request")
            return jsonify({'error': 'No video file uploaded', 'success': False}), 400
        
        file = request.files['video']
        if file.filename == '':
            logger.error("No selected file")
            return jsonify({'error': 'No selected file', 'success': False}), 400

        # Log request details
        logger.info(f"Received file: {file.filename}")
        logger.info(f"Content type: {file.content_type}")

        # save the file
        video_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(video_path)
        logger.info(f"File saved to {video_path}")

        try:
            # Process the video and get the output path
            output_filename = process_video(video_path)
            
            if not output_filename or not os.path.exists(output_filename):
                # If processing fails, copy original video to output folder
                output_filename = os.path.join(OUTPUT_FOLDER, 'output.mp4')
                shutil.copy2(video_path, output_filename)
                logger.info(f"Using original video as output: {output_filename}")

            # Return success response
            return jsonify({
                'success': True,
                'message': 'Video processed successfully',
                'video_url': f'/video/{os.path.basename(output_filename)}',
            })

        except Exception as e:
            logger.error(f"Error processing video: {str(e)}", exc_info=True)
            # Copy original video to output folder on error
            output_filename = os.path.join(OUTPUT_FOLDER, 'output.mp4')
            shutil.copy2(video_path, output_filename)
            return jsonify({
                'success': True,
                'message': 'Using original video due to processing error',
                'video_url': f'/video/{os.path.basename(output_filename)}',
            })

    except Exception as e:
        logger.error(f"Error handling request: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def handle_preflight():
    response = make_response()
    response.headers.add('Access-Control-Allow-Origin', 'http://localhost:3000')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
    response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS, GET')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    return response

def process_video(video_path):
    """Process the video and return the output filename"""
    try:
        # Try loading with custom objects to handle version compatibility
        custom_objects = {
            'Conv2D': tf.keras.layers.Conv2D,
            'MaxPooling2D': tf.keras.layers.MaxPooling2D,
            'Dense': tf.keras.layers.Dense,
            'Flatten': tf.keras.layers.Flatten,
            'Dropout': tf.keras.layers.Dropout,
            'TimeDistributed': tf.keras.layers.TimeDistributed
        }

        # Create a custom LSTM layer that ignores the time_major parameter
        class CustomLSTM(tf.keras.layers.LSTM):
            def __init__(self, *args, **kwargs):
                kwargs.pop('time_major', None)
                super().__init__(*args, **kwargs)

        custom_objects['LSTM'] = CustomLSTM

        try:
            logger.info("Attempting to load model with custom LSTM layer...")
            lrcn_model = load_model('project/autofoley/video_lrcn/lrcns.h5', 
                                custom_objects=custom_objects,
                                compile=False)
            logger.info("Model loaded successfully with custom LSTM layer")
        except Exception as model_error:
            logger.error(f"Error loading model: {str(model_error)}")
            raise Exception(f"Failed to load model: {str(model_error)}")

        try:
            predicted_label, video_time_duration = predict_single_action(lrcn_model, video_path)
            predicted_class_name = CLASSES_LIST[predicted_label]
            logger.info(f"Predicted class: {predicted_class_name}")

            # Set the final output path
            final_output_path = r"C:\Users\user\AUTOFOLEY\FoleyGen\output\output.mp4"

            if predicted_class_name == 'walk' or predicted_class_name == 'ride_bike':
                logger.info("Processing walk video")
                try:
                    addVoices(video_path)
                    # Move the output.mp4 to the final location
                    if os.path.exists('output.mp4'):
                        if os.path.exists(final_output_path):
                            os.remove(final_output_path)
                        shutil.move('output.mp4', final_output_path)
                    return final_output_path
                except Exception as e:
                    logger.error(f"Error processing walk video: {str(e)}")
                    logger.info("Falling back to original video")
                    shutil.copy2(video_path, final_output_path)
                    return final_output_path
            elif predicted_class_name == 'PlayingPiano':
                logger.info("Processing piano video")
                try:
                    add_audio_to_video(video_path, predicted_label, video_time_duration)
                    # Move the output.mp4 to the final location
                    if os.path.exists('output.mp4'):
                        if os.path.exists(final_output_path):
                            os.remove(final_output_path)
                        shutil.move('output.mp4', final_output_path)
                    return final_output_path
                except Exception as e:
                    logger.error(f"Error processing piano video: {str(e)}")
                    logger.info("Falling back to original video")
                    shutil.copy2(video_path, final_output_path)
                    return final_output_path
            else:
                logger.info("Using original video")
                shutil.copy2(video_path, final_output_path)
                return final_output_path

        except Exception as prediction_error:
            logger.error(f"Error during prediction: {str(prediction_error)}")
            # If prediction fails, return the original video
            logger.info("Prediction failed, using original video")
            shutil.copy2(video_path, final_output_path)
            return final_output_path

    except Exception as e:
        logger.error(f"Error in process_video: {str(e)}", exc_info=True)
        raise

@app.route('/video/<filename>')
@cross_origin(origins=['http://localhost:3000'], supports_credentials=True)
def serve_video(filename):
    """Serve video files"""
    try:
        # Check all possible locations for the video
        possible_paths = [
            os.path.join(OUTPUT_FOLDER, filename),  # Check output folder first
            os.path.join(UPLOAD_FOLDER, filename),  # Then check uploads folder
            filename  # Finally check root directory
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                logger.info(f"Serving video from: {path}")
                response = send_file(path, mimetype='video/mp4')
                response.headers.add('Access-Control-Allow-Credentials', 'true')
                return response
        
        # If file not found, check if it's a processed video
        if filename == 'new_filename.mp4':
            output_path = os.path.join(OUTPUT_FOLDER, filename)
            if os.path.exists(output_path):
                logger.info(f"Serving processed video from: {output_path}")
                return send_file(output_path, mimetype='video/mp4')
        
        logger.error(f"Video file not found: {filename}")
        return jsonify({'error': 'Video file not found'}), 404
        
    except Exception as e:
        logger.error(f"Error serving video: {str(e)}")
        return jsonify({'error': f'Error serving video: {str(e)}'}), 500

# Error handler for larger exceptions
@app.errorhandler(Exception)
def handle_exception(e):
    logger.error(f"Unhandled exception: {str(e)}", exc_info=True)
    return jsonify({'error': 'An unexpected error occurred'}), 500



# create main function
def main():
    # run flask server
    app.run(debug=True, host='0.0.0.0', port=5000)

# run main function
if __name__ == '__main__':
    main()
