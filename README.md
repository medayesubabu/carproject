# Raspberry Pi Smart Car

A Flask web application for remotely controlling a Raspberry Pi-based car, streaming camera video, and displaying YOLO object-detection results.

## Features

- Session-based login
- Live camera video streaming
- Forward, backward, left, right, and stop controls
- Adjustable motor speed
- YOLO object detection
- CPU, RAM, FPS, and detected-object status
- Automatic motor stop after command inactivity

## Configuration

Copy `.env.example` to `.env` and set strong values for `SECRET_KEY`, `CAR_USERNAME`, and `CAR_PASSWORD`.
