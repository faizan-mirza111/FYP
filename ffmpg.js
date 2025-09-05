import React, { useState, useEffect } from 'react';
import './ffmpg.css';

const VideoUploader = () => {
  const [videoSrc, setVideoSrc] = useState(null);
  const [processedVideoUrl, setProcessedVideoUrl] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);

  useEffect(() => {
    testServerConnection();
  }, []);

  const testServerConnection = async () => {
    try {
      const response = await fetch('http://localhost:5000/', {
        method: 'GET',
        headers: {
          'Accept': 'application/json',
          'Content-Type': 'application/json',
        },
        mode: 'cors'
      });
      
      if (response.ok) {
        console.log('Server connection successful');
        setError(null);
      } else {
        throw new Error('Server connection failed');
      }
    } catch (err) {
      console.error('Server connection test failed:', err);
      setError('Cannot connect to server. Please ensure the server is running.');
    }
  };

  const handleFileChange = (event) => {
    const file = event.target.files[0];
    if (file) {
      setError(null);
      setProcessedVideoUrl(null);
      setSelectedFile(file);

      // Use FileReader to create a data URL
      const reader = new FileReader();
      reader.onload = (e) => {
        setVideoSrc(e.target.result);
      };
      reader.onerror = () => {
        setError('Error reading the video file');
      };
      reader.readAsDataURL(file);

      // Handle upload separately
      handleVideoUpload(file);
    }
  };

  const handleVideoUpload = async (file) => {
    try {
      setLoading(true);
      setError('Uploading video...');

      const formData = new FormData();
      formData.append('video', file);

      const response = await fetch('http://localhost:5000/upload', {
        method: 'POST',
        body: formData,
        mode: 'cors',
        headers: {
          'Accept': 'application/json'
        }
      });

      console.log('Upload response status:', response.status);
      
      const data = await response.json();
      
      if (response.ok && data.success) {
        setError('Processing video...');
        /*const videoUrl = `http://localhost:5000${data.video_url}`;
        console.log('Video URL:', videoUrl);*/
        const videoUrl = `http://localhost:5000${data.video_url}?t=${Date.now()}`;
        setProcessedVideoUrl(videoUrl);
        setProcessedVideoUrl(videoUrl);
        setError(null);
      } else {
        throw new Error(data.error || 'Upload failed');
      }

    } catch (err) {
      console.error('Upload error:', err);
      setError(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    event.stopPropagation();
    
    const file = event.dataTransfer.files[0];
    if (file && file.type.startsWith('video/')) {
      handleFileChange({ target: { files: [file] } });
    } else {
      setError('Please drop a valid video file');
    }
  };

  const handleDragOver = (event) => {
    event.preventDefault();
    event.stopPropagation();
  };

  return (
    <div className="video-uploader-container">
      <div 
        className="upload-area"
        onDrop={handleDrop}
        onDragOver={handleDragOver}
      >
        <input
          type="file"
          accept="video/*"
          onChange={handleFileChange}
          className="file-input"
          id="video-input"
        />
        <label htmlFor="video-input" className="upload-label">
          {loading ? (
            <div className="loading-spinner">
              <div className="spinner"></div>
              <p>Processing video...</p>
            </div>
          ) : (
            <>
              <div className="upload-icon">📁</div>
              <p>Upload your video</p>
              <p className="upload-subtitle">or drag and drop here</p>
            </>
          )}
        </label>
      </div>

      {error && (
        <div className="error-message">
          {error}
        </div>
      )}

      <div className="video-preview-container">
        {videoSrc && (
          <div className="video-preview">
            <h3>Original Video (No Sound)</h3>
            <video 
              src={videoSrc}
              controls 
              className="video-player"
              muted
              playsInline
              preload="auto"
              style={{ width: '100%', height: 'auto' }}
            >
              <source src={videoSrc} type={selectedFile?.type || 'video/mp4'} />
              Your browser does not support the video tag.
            </video>
          </div>
        )}

        {processedVideoUrl && (
          <div className="video-preview">
            <h3>Processed Video (With Sound)</h3>
            <video 
              src={processedVideoUrl}
              controls 
              className="video-player"
              crossOrigin="anonymous"
              playsInline
              preload="auto"
              style={{ width: '100%', height: 'auto' }}
            />
          </div>
        )}
      </div>
    </div>
  );
};

export default VideoUploader;