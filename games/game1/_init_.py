"""
Flappy Bird Game Module
"""
from .game import FlappyBirdGame

# Export for game launcher - this is what the launcher looks for
Game = FlappyBirdGame

__all__ = ['FlappyBirdGame', 'Game']