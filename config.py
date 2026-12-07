import os


class Config:
  SECRET_KEY = os.environ.get('SECRET_KEY', 'change-this-in-production')
  USERNAME = os.environ.get('CAR_USERNAME', 'admin')
  PASSWORD = os.environ.get('CAR_PASSWORD', '')

  # Motor Driver Pin Definitions (BCM)
  ENA = 12
  IN1 = 17
  IN2 = 18
  IN3 = 22
  IN4 = 23
  ENB = 13

  # Camera Settings
  IM_WIDTH = 640
  IM_HEIGHT = 480
  FPS = 20
