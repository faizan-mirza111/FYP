import pickle
import cv2
import fluidsynth
import pretty_midi
import numpy as np
from collections import deque
from tensorflow.keras.models import load_model
from tensorflow.keras.layers import LSTM, Conv2D, Dense, Dropout, MaxPooling2D, Flatten
import tensorflow as tf
import os
import logging
from flask import Flask, render_template, request, jsonify, send_file, make_response
import json
# Configure logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
# Create handlers
console_handler = logging.StreamHandler()
file_handler = logging.FileHandler('audio_processing.log')

# Create formatters and add it to handlers
log_format = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
console_handler.setFormatter(log_format)
file_handler.setFormatter(log_format)

# Add handlers to the logger
logger.addHandler(console_handler)
logger.addHandler(file_handler)

from IPython.display import Audio, HTML
from moviepy.video.compositing.CompositeVideoClip import CompositeVideoClip
from moviepy.video.VideoClip import VideoClip, ColorClip, ImageClip, TextClip
from moviepy.editor import *
from music21 import note, instrument, chord, stream
from pydub import AudioSegment
from IPython.display import HTML
from base64 import b64encode
import logging
import subprocess

# Custom LSTM layer to handle time_major parameter
class CustomLSTM(LSTM):
    def __init__(self, *args, **kwargs):
        kwargs.pop('time_major', None)  # Remove time_major if present
        super().__init__(*args, **kwargs)

# Load models with custom objects
def load_models():
    try:
        # Update paths to match your actual file structure
        music_model_path = os.path.join('project', 'foleygen', 'music', 'trained_model', 'music_model.h5')
        lrcn_model_path = os.path.join('project', 'foleygen', 'video_lrcn', 'lrcn_model.h5')
        
        print(f"Looking for music model at: {os.path.abspath(music_model_path)}")
        print(f"Looking for LRCN model at: {os.path.abspath(lrcn_model_path)}")
        
        if not os.path.exists(music_model_path):
            print(f"Warning: Music model not found at {music_model_path}")
            return None, None
            
        if not os.path.exists(lrcn_model_path):
            print(f"Warning: LRCN model not found at {lrcn_model_path}")
            return None, None
            
        print("Found both model files, attempting to load...")
        
        # Define custom objects with all necessary layers
        custom_objects = {
            'LSTM': CustomLSTM,
            'Conv2D': Conv2D,
            'Dense': Dense,
            'Dropout': Dropout,
            'MaxPooling2D': MaxPooling2D,
            'Flatten': Flatten
        }
        
        music_model = load_model(music_model_path, 
                               custom_objects=custom_objects, 
                               compile=False)
        lrcn_model = load_model(lrcn_model_path,
                              custom_objects=custom_objects,
                              compile=False)
        print("Models loaded successfully!")
        return music_model, lrcn_model
    except Exception as e:
        print(f"Error loading models: {e}")
        import traceback
        traceback.print_exc()
        return None, None

# Load models
music_model, lrcn_model = load_models()

#3- -------------------------------Video Activity Recognition------------------------------------------- 



def predict_single_action(model, video_file_path):
    '''
    This will predict a single action using the model that is being performed in the video. 
    It is same function used while creating the lrcn_model. We used it there for testing purpose. 
    Args:
        model : The model to be used for making predictions . 
        video_file_path:  The path of the video stored in the disk on which the action recognition is to be performed.
    '''

    # Initialize the video_reader. 
    video_reader = cv2.VideoCapture(video_file_path)
    original_video_width = int(video_reader.get(cv2.CAP_PROP_FRAME_WIDTH))
    original_video_height = int(video_reader.get(cv2.CAP_PROP_FRAME_HEIGHT))

    frames_list = []

    # Get the number of frames in the video, and raise Error if not enough frames in the video .
    video_frames_count = int(video_reader.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = video_reader.get(cv2.CAP_PROP_FPS)

    if video_frames_count < VIDEO_SEQUENCE_LENGTH:
        print("ERROR : Not Enough Frames to make Predictions")
        return 

    # Calculate the interval after which frames will be added to the list.
    skip_frames_window = max(int(video_frames_count/VIDEO_SEQUENCE_LENGTH),1)

    for frame_counter in range(VIDEO_SEQUENCE_LENGTH):

        #Set the video_reader to the desired frame. 
        video_reader.set(cv2.CAP_PROP_POS_FRAMES, frame_counter * skip_frames_window)
        success, frame = video_reader.read() 

        # Check if frame is not read properly then break the loop.
        if not success:
            print("Video Reading Failed")
            break

        # Resize, normalize and append
        resized_frame = cv2.resize(frame, (VIDEO_IMAGE_HEIGHT, VIDEO_IMAGE_WIDTH))
        normalized_frame = resized_frame / 255
        frames_list.append(normalized_frame)

    #Make prediction 
    predicted_labels_probabilities = model.predict(np.expand_dims(frames_list, axis = 0))[0]
    predicted_label = np.argmax(predicted_labels_probabilities)
    predicted_class_name = CLASSES_LIST[predicted_label]

    # Print Result
    print(f'Action Predicted: {predicted_class_name}\nConfidence: {predicted_labels_probabilities[predicted_label] * 100}')
    
   
    
    
    # Release Resources 
    video_reader.release()
    return predicted_label, round(video_frames_count/fps)


with open('project/autofoley/video_lrcn/lrcn_helpers', 'rb') as filepath:
    lrcn_helpers = pickle.load(filepath)
VIDEO_SEQUENCE_LENGTH = lrcn_helpers[0]
VIDEO_IMAGE_HEIGHT, VIDEO_IMAGE_WIDTH = lrcn_helpers[1],lrcn_helpers[2]
# CLASSES_LIST = lrcn_helpers[3]


# Make Prediction
input_video_file_path = f'project/foleygen/video_lrcn/lrcn_test_video.mp4'

# Perform Single Prediction on the Test Video.
# predicted_label,video_time_duration = predict_single_action(lrcn_model, input_video_file_path)


video_path = f'{input_video_file_path}'
'''
app = Flask(__name__)
@app.route('/predict', methods=['POST'])
def predict(model):
    frames_list = []
    predicted_labels_probabilities = model.predict(np.expand_dims(frames_list, axis = 0))[0]
    predicted_label = np.argmax(predicted_labels_probabilities)
    predicted_class_name = CLASSES_LIST[predicted_label]
    result = {
         'action': predicted_class_name,
         'confidence': f"{predicted_labels_probabilities[predicted_label] * 100:.2f}%"
     }
    return jsonify(result)
'''
#-------------------------------------adding generated music--------------------------------------------------------
def generate_music_notes(model, how_many_notes, network_input, pitch_names, n_vocab):
    int_to_note_dict = dict((counter, note) for counter, note in enumerate(pitch_names))

    random_start_point = np.random.randint(0, len(network_input)-1)

    pattern = network_input[random_start_point]
    generated_notes = []

    for notes_counter in range(how_many_notes):
        reshaped_input = np.reshape(pattern, (1, len(pattern), 1))
        normalized_input = reshaped_input / float(n_vocab)

        predicted_next_seq = np.argmax(model.predict(normalized_input, verbose = 0))
        # predicted_next_seq = np.random.choice(Y_train.shape[1], 1, p=model.predict(normalized_input, verbose = 0)[0])[0]
        predicted_next_note = int_to_note_dict[predicted_next_seq]

        generated_notes.append(predicted_next_note)

        pattern = pattern[1:]
        pattern.append(predicted_next_seq)
    
    return generated_notes

def create_midi(prediction_output, output_path):
    """ convert the output from the prediction to notes and create a midi file
        from the notes """
    offset = 0
    output_notes = []

    # create note and chord objects based on the values generated by the model
    for pattern in prediction_output:
        # pattern is a chord
        if ('.' in pattern) or pattern.isdigit():
            notes_in_chord = pattern.split('.')
            notes = []
            for current_note in notes_in_chord:
                new_note = note.Note(int(current_note))
                new_note.storedInstrument = instrument.Piano()
                notes.append(new_note)
            new_chord = chord.Chord(notes)
            new_chord.offset = offset
            output_notes.append(new_chord)
        # pattern is a note
        else:
            new_note = note.Note(pattern)
            new_note.offset = offset
            new_note.storedInstrument = instrument.Piano()
            output_notes.append(new_note)

        # increase offset each iteration so that notes do not stack
        offset += 0.5

    midi_stream = stream.Stream(output_notes)

    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    midi_stream.write('midi', fp=output_path)

_SAMPLING_RATE = 44100
def display_audio(pm: pretty_midi.PrettyMIDI, seconds=30):
  waveform = pm.fluidsynth(fs=_SAMPLING_RATE)
  # Take a sample of the generated waveform to mitigate kernel resets
  waveform_short = waveform[:seconds*_SAMPLING_RATE]
  return display(Audio(waveform_short, rate=_SAMPLING_RATE))


with open('project/foleygen/music/music_helpers', 'rb') as filepath:
    music_helpers = pickle.load(filepath)

MUSIC_SEQUENCE_LENGTH = music_helpers[0]
network_input = music_helpers[1]
loaded_midi_notes = music_helpers[2] 

music_vocab = set(loaded_midi_notes)
pitch_names = sorted(music_vocab)
n_vocab = len(music_vocab)

#---------------------------------------Adding audio to video-----------------------------------------------------
import os
import subprocess

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('file_creation.log'),
        logging.StreamHandler()
    ]
)

def add_audio_to_video(video_path, predicted_label, video_time_duration):
    """Generate and add music to video"""
    logger.info(f"Starting audio generation for video: {video_path}")
    
    # Create output directory if it doesn't exist
    output_dir = r"C:\Users\user\AUTOFOLEY\FoleyGen\output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        logger.info(f"Created output directory: {output_dir}")
    
    # Define output paths
    midi_path = os.path.join(output_dir, 'test_output.mid')
    wav_path = os.path.join(output_dir, 'output.wav')
    final_output = os.path.join(output_dir, 'output.mp4')
    
    try:
        # Check FluidSynth installation
        fluidsynth_path = r"C:\tools\fluidsynth\bin\fluidsynth.exe"
        if not os.path.exists(fluidsynth_path):
            logger.error(f"FluidSynth not found at {fluidsynth_path}")
            raise FileNotFoundError(f"FluidSynth not found at {fluidsynth_path}")
        logger.info(f"Found FluidSynth at {fluidsynth_path}")

        logger.info("Generating music notes...")
        notes = generate_music_notes(music_model, 5*video_time_duration, network_input, pitch_names, n_vocab)
        
        logger.info(f"Creating MIDI file at {midi_path}...")
        create_midi(notes, midi_path)  # Pass the midi_path to create_midi
        if not os.path.exists(midi_path):
            raise FileNotFoundError(f"MIDI file was not created at {midi_path}")
        logger.info("MIDI file created successfully")
        
        # Check soundfont file
        soundfont_path = r"C:\soundfonts\FluidR3_GM.sf2"
        if not os.path.exists(soundfont_path):
            # Try to download if not exists
            logger.info("Soundfont file not found, attempting to download...")
            os.makedirs(os.path.dirname(soundfont_path), exist_ok=True)
            try:
                import urllib.request
                # Try multiple mirror URLs
                urls = [
                    "https://github.com/FluidSynth/fluidsynth/raw/master/sf2/VintageDreamsWaves-v2.sf2",
                    "https://archive.org/download/fluid-soundfont/FluidR3_GM.sf2",
                    "https://gleitz.github.io/midi-js-soundfonts/FluidR3_GM/FluidR3_GM.sf2"
                ]
                
                downloaded = False
                for url in urls:
                    try:
                        logger.info(f"Attempting to download from: {url}")
                        urllib.request.urlretrieve(url, soundfont_path)
                        downloaded = True
                        logger.info("Successfully downloaded soundfont file")
                        break
                    except Exception as e:
                        logger.warning(f"Failed to download from {url}: {str(e)}")
                        continue
                
                if not downloaded:
                    raise Exception("All download attempts failed")
                    
            except Exception as e:
                logger.error(f"Failed to download soundfont: {str(e)}")
                # If download fails, try to use a default soundfont that might be installed with FluidSynth
                default_soundfont = os.path.join(os.path.dirname(fluidsynth_path), "..", "share", "soundfonts", "default.sf2")
                if os.path.exists(default_soundfont):
                    logger.info(f"Using default soundfont at: {default_soundfont}")
                    soundfont_path = default_soundfont
                else:
                    raise FileNotFoundError("Could not find or download soundfont file")
        
        logger.info("Converting MIDI to WAV...")
        # First verify FluidSynth is working
        try:
            version_cmd = f'"{fluidsynth_path}" --version'
            logger.info(f"Checking FluidSynth version: {version_cmd}")
            version_result = subprocess.run(version_cmd, shell=True, capture_output=True, text=True)
            logger.info(f"FluidSynth version output: {version_result.stdout}")
            if version_result.stderr:
                logger.warning(f"FluidSynth version stderr: {version_result.stderr}")
        except Exception as e:
            logger.error(f"Error checking FluidSynth version: {str(e)}")

        # More detailed FluidSynth command with explicit parameters
        wav_command = f'"{fluidsynth_path}" -T wav -F "{wav_path}" -O s16 -r 44100 -g 1.0 -C 0 -R 0 -c 2 "{soundfont_path}" "{midi_path}"'
        logger.info(f"Running command: {wav_command}")
        
        try:
            # Run FluidSynth with shell=True for Windows
            process = subprocess.run(
                wav_command,
                shell=True,
                capture_output=True,
                text=True,
                check=True
            )
            
            if process.stdout:
                logger.info(f"FluidSynth stdout: {process.stdout}")
            if process.stderr:
                logger.warning(f"FluidSynth stderr: {process.stderr}")
                
            logger.info("WAV file created successfully")
            
        except subprocess.CalledProcessError as e:
            logger.error(f"FluidSynth failed with return code {e.returncode}")
            logger.error(f"stdout: {e.stdout}")
            logger.error(f"stderr: {e.stderr}")
            raise RuntimeError(f"FluidSynth failed: {e.stderr if e.stderr else 'No error output available'}")
        except Exception as e:
            logger.error(f"Error running FluidSynth: {str(e)}")
            raise
        
        if not os.path.exists(wav_path):
            raise FileNotFoundError(f"WAV file was not created at {wav_path}")
        
        logger.info("Combining audio and video...")
        video = VideoFileClip(video_path)
        audio = AudioFileClip(wav_path)
        final_video = video.set_audio(audio)
        
        logger.info(f"Writing final video to {final_output}")
        final_video.write_videofile(
            final_output,
            codec='libx264',
            audio_codec='aac',
            audio_fps=44100,
            temp_audiofile='temp-audio.m4a',
            remove_temp=True
        )
        
        if not os.path.exists(final_output):
            raise FileNotFoundError(f"Final video file was not created at {final_output}")
        
        logger.info(f"Video processing completed. Output saved to: {final_output}")
        
        # Clean up temporary files
        for temp_file in [midi_path, wav_path]:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
                    logger.info(f"Cleaned up temporary file: {temp_file}")
            except Exception as e:
                logger.warning(f"Failed to clean up {temp_file}: {str(e)}")
        
        return final_output
        
    except Exception as e:
        logger.error(f"Error in add_audio_to_video: {str(e)}", exc_info=True)
        # Clean up any temporary files that might have been created
        for temp_file in [midi_path, wav_path]:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
                    logger.info(f"Cleaned up temporary file after error: {temp_file}")
            except Exception as cleanup_error:
                logger.warning(f"Failed to clean up {temp_file}: {str(cleanup_error)}")
        raise


def getActions(model, video_file_path):

    print("Here")
    #Defining Parameters for the pre-processing
    VIDEO_IMAGE_HEIGHT, VIDEO_IMAGE_WIDTH = 64, 64
    SEQUENCE_LENGTH = 60
    DATASET_DIR = 'UCF50'       #Our Dataset directory
    CLASSES_LIST = ["PlayingPiano", "Swing", "Rowing", "HorseRidding", "Basketball"]

    #Intializing video_reader and video_writer objects. 
    video_reader = cv2.VideoCapture(video_file_path)
    original_video_height = int(video_reader.get(cv2.CAP_PROP_FRAME_HEIGHT))
    original_video_width = int(video_reader.get(cv2.CAP_PROP_FRAME_WIDTH))
    # video_writer = cv2.VideoWriter(output_file_path, cv2.VideoWriter_fourcc(*'mp4v'), video_reader.get(cv2.CAP_PROP_FPS), (original_video_width, original_video_height))

    
    # As soon our queue will become equal to the SEQUENCE_LENGTH, we make prediction . 
    frames_queue = deque(maxlen = SEQUENCE_LENGTH)
    predicted_activity_name = []

    while video_reader.isOpened():
        success, frame = video_reader.read()

        if not success : 
            print("Video Reading Failed\n")
            break
        
        #Resize, normalize, and append the frames to the queue. 
        resized_frame = cv2.resize(frame, (VIDEO_IMAGE_HEIGHT, VIDEO_IMAGE_WIDTH))
        normalized_frame = resized_frame / 255.0
        frames_queue.append(normalized_frame)

        #If queue size becomes equal to SEQUENCE_LENGTH, make prediction using the "model". 
        if len(frames_queue) == SEQUENCE_LENGTH:
            # print(")))))))))))))))))))))))))))))))))))))))")
            predicted_labels = model.predict(np.expand_dims(frames_queue, axis = 0))[0]
            predicted_activity_index = np.argmax(predicted_labels)
            predictedname = CLASSES_LIST[predicted_activity_index]
            predicted_activity_name.append(predictedname)
    
    #Release the resources 
    video_reader.release()
    predicted_activity_name = list(set(predicted_activity_name))

    return predicted_activity_name

#-------------------------------Defining Parameters for the pre-processing---------------------------------------------
VIDEO_IMAGE_HEIGHT, VIDEO_IMAGE_WIDTH = 64, 64
SEQUENCE_LENGTH = 60
DATASET_DIR = 'UCF50'       #Our Dataset directory
CLASSES_LIST = ["PlayingPiano", "Basketball", "walk", "shoot_gun", "run","Rowing","ride_bike","ride_horse", "clap", "Drumming"]


def predict_on_video(model, video_file_path, output_file_path):
    """
    This function reads the video and save the prediction annotated video . 
    Args: 
        model : model to be used for the prediction 
        video_file_path : path to the video on which prediction needs to be done. 
        output_file_path: path where to save the annotated video. 
    Returns : 
        None 
    """
    try:
        #Intializing video_reader and video_writer objects. 
        video_reader = cv2.VideoCapture(video_file_path)
        if not video_reader.isOpened():
            raise Exception("Failed to open input video file")
            
        original_video_height = int(video_reader.get(cv2.CAP_PROP_FRAME_HEIGHT))
        original_video_width = int(video_reader.get(cv2.CAP_PROP_FRAME_WIDTH))
        fps = video_reader.get(cv2.CAP_PROP_FPS)
        
        # Use a more compatible codec
        fourcc = cv2.VideoWriter_fourcc(*'avc1')  # H.264 codec
        video_writer = cv2.VideoWriter(output_file_path, fourcc, fps, (original_video_width, original_video_height))
        
        if not video_writer.isOpened():
            raise Exception("Failed to create output video file")
        
        # As soon our queue will become equal to the SEQUENCE_LENGTH, we make prediction . 
        frames_queue = deque(maxlen = SEQUENCE_LENGTH)
        predicted_activity_name = '---'

        while video_reader.isOpened():
            success, frame = video_reader.read()

            if not success:
                print("Video Reading Failed\n")
                break
            
            #Resize, normalize, and append the frames to the queue. 
            resized_frame = cv2.resize(frame, (VIDEO_IMAGE_HEIGHT, VIDEO_IMAGE_WIDTH))
            normalized_frame = resized_frame / 255.0
            frames_queue.append(normalized_frame)

            #If queue size becomes equal to SEQUENCE_LENGTH, make prediction using the "model". 
            if len(frames_queue) == SEQUENCE_LENGTH:
                predicted_labels = model.predict(np.expand_dims(frames_queue, axis = 0))[0]
                predicted_activity_index = np.argmax(predicted_labels)
                predicted_activity_name = CLASSES_LIST[predicted_activity_index]

            #Append the prediction on the frame . 
            cv2.putText(frame, predicted_activity_name, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            video_writer.write(frame)
        
        #Release the resources 
        video_reader.release()
        video_writer.release()
        
        print(f"Successfully created output video at: {output_file_path}")
        
    except Exception as e:
        print(f"Error in predict_on_video: {str(e)}")
        if 'video_reader' in locals():
            video_reader.release()
        if 'video_writer' in locals():
            video_writer.release()
        raise
