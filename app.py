from flask import Flask, request, render_template, send_file, jsonify
from flask_cors import CORS
import os
from werkzeug.utils import secure_filename
from models import add_audio_to_video, getActions
import tensorflow as tf
from tensorflow.keras.models import load_model
import numpy as np
import json
import sys
import cv2
import time
from flask_cors import CORS, cross_origin
from Action_Recognition import *
import requests
from models import *
from Action_Recognition.poseDetection import *

#------------------------------------------creating backend api---------------------------------------------

app = Flask(__name__)
CORS(app, resources={
    r"/*": {
        "origins": ["http://localhost:3000"],
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type"],
        "supports_credentials": True,
        "expose_headers": ["Content-Range", "Content-Length", "Accept-Ranges"]
    }
})

app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'  # New folder for processed videos
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov'}

# Load the model with custom objects
def load_custom_model(model_path):
    try:
        # Try loading with custom_objects first
        model = load_model(model_path, compile=False)
    except ValueError as e:
        if "Unrecognized keyword arguments passed to LSTM" in str(e):
            # If that fails, try loading with custom LSTM layer
            from tensorflow.keras.layers import LSTM
            custom_objects = {
                'LSTM': lambda *args, **kwargs: LSTM(*args, **{k: v for k, v in kwargs.items() if k != 'time_major'})
            }
            model = load_model(model_path, custom_objects=custom_objects, compile=False)
        else:
            raise e
    return model

# Load models
try:
    music_model = load_custom_model('project/foleygen/music/trained_model/music_model.h5')
    lrcn_model = load_custom_model('project/foleygen/video_lrcn/trained_model/lrcn_model.h5')
except Exception as e:
    print(f"Error loading models: {e}")
    music_model = None
    lrcn_model = None

# Ensure required folders exist
for folder in [app.config['UPLOAD_FOLDER'], app.config['OUTPUT_FOLDER']]:
    if not os.path.exists(folder):
        os.makedirs(folder)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
@cross_origin()
def upload_file():
    if 'video' not in request.files:
        return jsonify({'error': 'No video file provided'}), 400
    
    file = request.files['video']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    try:
        # Save uploaded file
        filename = secure_filename(file.filename)
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(input_path)

        # Process the video
        if lrcn_model is None:
            return jsonify({'error': 'Action recognition model not loaded'}), 500

        # Get prediction
        predicted_label, video_time_duration = predict_single_action(lrcn_model, input_path)
        predicted_class_name = CLASSES_LIST[predicted_label]

        # Process based on prediction
        output_filename = f"processed_{filename}"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

        if predicted_class_name in ['walk', 'ride_bike']:
            addVoices(input_path)
            if os.path.exists('output.mp4'):
                os.rename('output.mp4', output_path)
        elif predicted_class_name == 'PlayingPiano':
            add_audio_to_video(input_path, predicted_label, video_time_duration)
            if os.path.exists('new_filename.mp4'):
                os.rename('new_filename.mp4', output_path)
        else:
            # If no processing needed, copy input to output
            import shutil
            shutil.copy2(input_path, output_path)

        return jsonify({
            'success': True,
            'filename': output_filename,
            'action': predicted_class_name
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/video/<filename>')
@cross_origin()
def serve_video(filename):
    try:
        # First try to find the video in the output folder
        video_path = os.path.join(app.config['OUTPUT_FOLDER'], filename)
        if not os.path.exists(video_path):
            # If not found in output, try the upload folder
            video_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            if not os.path.exists(video_path):
                return jsonify({'error': 'Video not found'}), 404

        # Send file with proper headers for video streaming
        response = send_file(
            video_path,
            mimetype='video/mp4',
            as_attachment=True,
            download_name=filename
        )
        
        # Add necessary headers for video streaming and CORS
        response.headers['Accept-Ranges'] = 'bytes'
        response.headers['Content-Length'] = os.path.getsize(video_path)
        response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        return response

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)