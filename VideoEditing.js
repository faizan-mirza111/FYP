import React, { useRef, useState } from "react";
import VideoWrapper from "./VideoWrapper";
import videojs from "video.js";
import { uploadAndProcessVideo, getProcessedVideo } from "../services/videoService";
import { Button, Form, Progress, Alert } from "reactstrap";
import "./VideoEditing.css";

const VideoEditing = () => {
  const playerRef = useRef(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [videoUrl, setVideoUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [progress, setProgress] = useState(0);
  const [processedAction, setProcessedAction] = useState(null);

  const videoJsOptions = {
    autoplay: false,
    controls: true,
    responsive: true,
    fluid: true,
    sources: videoUrl ? [
      {
        src: videoUrl,
        type: "video/mp4",
      },
    ] : [],
  };

  const handlePlayerReady = (player) => {
    playerRef.current = player;
  };

  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedFile(file);
      setVideoUrl(URL.createObjectURL(file));
      setProcessedAction(null);
      setError(null);
    }
  };

  const handleUploadAndProcess = async () => {
    if (!selectedFile) {
      setError("Please select a video file first");
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setProgress(20);

      // Upload and process video
      const result = await uploadAndProcessVideo(selectedFile);
      setProgress(60);
      
      if (result.success && result.filename) {
        // Get the processed video
        const processedVideoUrl = await getProcessedVideo(result.filename);
        setVideoUrl(processedVideoUrl);
        setProcessedAction(result.action);
        setProgress(100);
      } else {
        throw new Error('Processing failed');
      }
    } catch (error) {
      setError(error.message);
      setProgress(0);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="video-editing-container">
      <Form>
        <div className="mb-3">
          <input
            type="file"
            className="form-control"
            accept="video/*"
            onChange={handleFileSelect}
            disabled={loading}
          />
        </div>
        
        {error && (
          <Alert color="danger" className="mb-3">
            {error}
          </Alert>
        )}

        {progress > 0 && (
          <Progress value={progress} className="mb-3">
            {progress}%
          </Progress>
        )}

        <Button
          color="primary"
          onClick={handleUploadAndProcess}
          disabled={!selectedFile || loading}
          className="mb-3"
        >
          {loading ? "Processing..." : "Process Video"}
        </Button>

        {processedAction && (
          <Alert color="success" className="mb-3">
            Detected action: {processedAction}
          </Alert>
        )}
      </Form>

      <div className="video-player-container">
        <VideoWrapper options={videoJsOptions} onReady={handlePlayerReady} />
      </div>
    </div>
  );
};

export default VideoEditing;
