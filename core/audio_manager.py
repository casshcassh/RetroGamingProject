"""
Audio management system for game sounds and music
"""
import pygame
import os
from typing import Dict, Optional

class AudioManager:
    def __init__(self):
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        
        self.master_volume = 0.7
        self.music_volume = 0.5
        self.sfx_volume = 0.8
        
        self.current_music = None
        self.sounds: Dict[str, pygame.mixer.Sound] = {}
        self.music_tracks: Dict[str, str] = {}
        
        self.load_audio_assets()
    
    def load_audio_assets(self):
        """Load all audio files from assets directory"""
        assets_dir = "assets/sounds"
        
        if not os.path.exists(assets_dir):
            print(f"Audio assets directory not found: {assets_dir}")
            return
        
        # Load sound effects
        sfx_dir = os.path.join(assets_dir, "sfx")
        if os.path.exists(sfx_dir):
            for file in os.listdir(sfx_dir):
                if file.endswith(('.wav', '.ogg', '.mp3')):
                    name = os.path.splitext(file)[0]
                    try:
                        self.sounds[name] = pygame.mixer.Sound(
                            os.path.join(sfx_dir, file)
                        )
                        self.sounds[name].set_volume(self.sfx_volume * self.master_volume)
                    except Exception as e:
                        print(f"Failed to load sound {file}: {e}")
        
        # Map music tracks
        music_dir = os.path.join(assets_dir, "music")
        if os.path.exists(music_dir):
            for file in os.listdir(music_dir):
                if file.endswith(('.wav', '.ogg', '.mp3')):
                    name = os.path.splitext(file)[0]
                    self.music_tracks[name] = os.path.join(music_dir, file)
    
    def play_sound(self, sound_name: str, volume: Optional[float] = None):
        """Play a sound effect"""
        if sound_name in self.sounds:
            sound = self.sounds[sound_name]
            if volume is not None:
                sound.set_volume(volume * self.master_volume)
            sound.play()
        else:
            print(f"Sound '{sound_name}' not found")
    
    def play_music(self, track_name: str, loop: bool = True):
        """Play background music"""
        if track_name in self.music_tracks:
            try:
                pygame.mixer.music.load(self.music_tracks[track_name])
                pygame.mixer.music.set_volume(self.music_volume * self.master_volume)
                pygame.mixer.music.play(-1 if loop else 0)
                self.current_music = track_name
            except Exception as e:
                print(f"Failed to play music {track_name}: {e}")
        else:
            print(f"Music track '{track_name}' not found")
    
    def stop_music(self):
        """Stop current music"""
        pygame.mixer.music.stop()
        self.current_music = None
    
    def pause_music(self):
        """Pause current music"""
        pygame.mixer.music.pause()
    
    def resume_music(self):
        """Resume paused music"""
        pygame.mixer.music.unpause()
    
    def set_master_volume(self, volume: float):
        """Set master volume (0.0 to 1.0)"""
        self.master_volume = max(0.0, min(1.0, volume))
        self.update_volumes()
    
    def set_music_volume(self, volume: float):
        """Set music volume (0.0 to 1.0)"""
        self.music_volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.music_volume * self.master_volume)
    
    def set_sfx_volume(self, volume: float):
        """Set sound effects volume (0.0 to 1.0)"""
        self.sfx_volume = max(0.0, min(1.0, volume))
        for sound in self.sounds.values():
            sound.set_volume(self.sfx_volume * self.master_volume)
    
    def update_volumes(self):
        """Update all volume settings"""
        pygame.mixer.music.set_volume(self.music_volume * self.master_volume)
        for sound in self.sounds.values():
            sound.set_volume(self.sfx_volume * self.master_volume)
    
    def get_volume_info(self) -> Dict[str, float]:
        """Get current volume settings"""
        return {
            'master': self.master_volume,
            'music': self.music_volume,
            'sfx': self.sfx_volume
        }
    
    def cleanup(self):
        """Cleanup audio resources"""
        pygame.mixer.quit()