from models import add_audio_to_video
from models import create_midi
from models import getActions
from flask import Flask, request  
from moviepy.editor import VideoFileClip
  
app = Flask(__name__)
  

@app.route('/upload', methods=['POST'])
def upload():
    # print("Here")
    # Get the video file from the request
    video = request.files['video']

    # Save the video file to the server's file system
    video.save('uploaded_video.mp4')

    # Return a response to the client
    return 'Video uploaded successfully!'

#@app.route('/')
def hello():
    return 'Hello, World!'
#create a flask route to add audio to video

#@app.route('/add_audio_to_video') 
def add_audio_to_video_route():
    try: 
        # Get the video path
        video_path = 'uploaded_video.mp4'
        
        # Get video duration using moviepy
        video = VideoFileClip(video_path)
        video_time_duration = video.duration
        video.close()

        # getActions(video_path, 0, video_time_duration)
        # Process the video with add_audio_to_video function
        add_audio_to_video(video_path, 0, video_time_duration)  # Using 0 as default label for now
        
        return "Audio added to video successfully! Check new_filename.mp4 for the result."
    except Exception as e:
        return f"Error processing video: {str(e)}"

#create main function


if __name__ == '__main__':
    app.run(debug=True)



