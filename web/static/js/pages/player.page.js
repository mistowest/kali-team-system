// Player page - Video player for watching episodes

import { getEpisode } from '../api/episodes.js';
import { getWatchUrl } from '../api/episodes.js';
import { getUser, isUserAuthenticated } from '../state/authStore.js';
import { getEpisode as getPlayerEpisode, setPlaying, setCurrentTime, isPlaying, getCurrentTime, getVolume, setVolume, getQuality, setQuality } from '../state/playerStore.js';
import { onPlayerChange } from '../state/playerStore.js';
import { onAuthChange } from '../state/authStore.js';

// DOM elements
const playerContainer = document.getElementById('player-container');
const playerVideo = document.getElementById('player-video');
const playPauseBtn = document.getElementById('play-pause-btn');
const stopBtn = document.getElementById('stop-btn');
const currentTimeEl = document.getElementById('current-time');
const durationEl = document.getElementById('duration');
const progressBar = document.getElementById('progress-bar');
const progressFill = document.getElementById('progress-fill');
const volumeBtn = document.getElementById('volume-btn');
const volumeSlider = document.getElementById('volume-slider');
const volumeValue = document.getElementById('volume-value');
const qualityBtn = document.getElementById('quality-btn');
const qualityOptions = document.getElementById('quality-options');
const fullscreenBtn = document.getElementById('fullscreen-btn');
const miniPlayerBtn = document.getElementById('mini-player-btn');
const loadingIndicator = document.getElementById('loading');
const errorMessage = document.getElementById('error-message');
const episodeTitleEl = document.getElementById('episode-title');
const animeTitleEl = document.getElementById('anime-title');

// State
let currentEpisode = null;
let isFullscreen = false;
let isMiniPlayer = false;
let currentSignedUrl = null;

/**
 * Initialize the player page
 */
async function initPlayerPage() {
  // Get episode ID from URL
  const urlParams = new URLSearchParams(window.location.search);
  const episodeId = urlParams.get('episode');

  if (!episodeId) {
    showError('ID do episodio não fornecido');
    return;
  }

  showLoading();

  try {
    // Fetch episode data
    const episodeResponse = await getEpisode(episodeId);
    currentEpisode = episodeResponse.data;

    if (!currentEpisode) {
      showError('Episodio não encontrado');
      return;
    }

    // Check if user can watch premium content
    const user = getUser();
    const canWatchPremium = user && user.tipo_plano === 'premium';

    if (currentEpisode.premium_only && !canWatchPremium) {
      showError('Este episodio requer assinatura premium');
      return;
    }

    // Get watch URL (signed URL)
    const watchResponse = await getWatchUrl(episodeId);
    if (!watchResponse.success || !watchResponse.data || !watchResponse.data.signed_url) {
      throw new Error('Não foi possível obter URL de acesso');
    }

    currentSignedUrl = watchResponse.data.signed_url;

    // Set up UI
    setupPlayerUI();
    setupEventListeners();
    loadEpisodeInfo();

    // Set up auth listener (in case user's plan changes while watching)
    onAuthChange('auth:userUpdate', handleAuthChange);

    // Set up player state listeners
    onPlayerChange('player:play', () => updatePlayPauseButton(true));
    onPlayerChange('player:pause', () => updatePlayPauseButton(false));
    onPlayerChange('player:timeUpdate', (e) => {
      if (!playerVideo.seeking) {
        currentTimeEl.textContent = formatTime(e.detail.currentTime);
        updateProgressBar(e.detail.currentTime);
      }
    });
    onPlayerChange('player:volumeChange', (e) => {
      volumeSlider.value = e.detail.volume;
      volumeValue.textContent = `${Math.round(e.detail.volume * 100)}%`;
      updateVolumeIcon(e.detail.volume);
    });
    onPlayerChange('player:qualityChange', (e) => {
      qualityBtn.textContent = e.detail.quality.toUpperCase();
    });

    // Load the video
    loadVideo();
  } catch (error) {
    console.error('Error initializing player:', error);
    showError(error.message || 'Erro ao inicializar o player');
  } finally {
    hideLoading();
  }
}

/**
 * Set up player UI with initial values
 */
function setupPlayerUI() {
  // Set initial time displays
  currentTimeEl.textContent = '00:00';
  durationEl.textContent = '00:00';

  // Set initial volume
  volumeSlider.value = getVolume() || 0.8;
  volumeValue.textContent = `${Math.round((getVolume() || 0.8) * 100)}%`;
  updateVolumeIcon(getVolume() || 0.8);

  // Set initial quality
  qualityBtn.textContent = (getQuality() || 'auto').toUpperCase();

  // Update play/pause button
  updatePlayPauseButton(isPlaying());
}

/**
 * Set up event listeners
 */
function setupEventListeners() {
  // Play/pause button
  playPauseBtn.addEventListener('click', togglePlayPause);

  // Stop button
  stopBtn.addEventListener('click', stopVideo);

  // Progress bar click
  progressBar.addEventListener('click', seekFromClick);

  // Video events
  playerVideo.addEventListener('timeupdate', handleTimeUpdate);
  playerVideo.addEventListener('loadedmetadata', handleLoadedMetadata);
  playerVideo.addEventListener('ended', handleVideoEnded);
  playerVideo.addEventListener('error', handleVideoError);

  // Volume controls
  volumeBtn.addEventListener('click', toggleVolume);
  volumeSlider.addEventListener('input', handleVolumeChange);
  volumeSlider.addEventListener('change', handleVolumeChange);

  // Quality controls
  qualityBtn.addEventListener('click', toggleQualityOptions);
  qualityOptions.addEventListener('click', handleQualitySelect);

  // Fullscreen
  fullscreenBtn.addEventListener('click', toggleFullscreen);

  // Mini player
  miniPlayerBtn.addEventListener('click', toggleMiniPlayer);

  // Keyboard shortcuts
  document.addEventListener('keydown', handleKeyboardShortcuts);
}

/**
 * Load episode information
 */
function loadEpisodeInfo() {
  if (episodeTitleEl) episodeTitleEl.textContent = `Episódio ${currentEpisode.numero}`;
  if (animeTitleEl) animeTitleEl.textContent = currentEpisode.anime_id; // In real app, we'd fetch anime title
}

/**
 * Load video into player
 */
function loadVideo() {
  if (!currentSignedUrl) return;

  playerVideo.src = currentSignedUrl;
  playerVideo.load();
}

/**
 * Toggle play/pause
 */
function togglePlayPause() {
  if (isPlaying()) {
    pauseVideo();
  } else {
    playVideo();
  }
}

/**
 * Play video
 */
function playVideo() {
  if (!playerVideo.src) {
    loadVideo();
  }

  playerVideo.play().catch(error => {
    console.error('Error playing video:', error);
    showError('Erro ao reproduzir vídeo');
  });
}

/**
 * Pause video
 */
function pauseVideo() {
  playerVideo.pause();
}

/**
 * Stop video
 */
function stopVideo() {
  playerVideo.pause();
  playerVideo.currentTime = 0;
  setPlaying(false);
  setCurrentTime(0);
}

/**
 * Handle time update event
 */
function handleTimeUpdate() {
  const currentTime = playerVideo.currentTime;
  const duration = playerVideo.duration;

  // Update time display
  currentTimeEl.textContent = formatTime(currentTime);
  if (duration) {
    durationEl.textContent = formatTime(duration);
  }

  // Update progress bar
  updateProgressBar(currentTime);

  // Update player store
  setPlaying(!playerVideo.paused);
  setCurrentTime(currentTime);
}

/**
 * Handle loaded metadata
 */
function handleLoadedMetadata() {
  const duration = playerVideo.duration;
  if (duration) {
    durationEl.textContent = formatTime(duration);
  }
}

/**
 * Handle video ended
 */
function handleVideoEnded() {
  setPlaying(false);
  setCurrentTime(0);
  // In a real app, we might auto-play next episode
}

/**
 * Handle video error
 */
function handleVideoError() {
  showError('Erro ao reproduzir vídeo');
}

/**
 * Seek from progress bar click
 * @param {Event} e - Click event
 */
function seekFromClick(e) {
  const rect = progressBar.getBoundingClientRect();
  const percent = (e.clientX - rect.left) / rect.width;
  const seekTime = percent * playerVideo.duration;

  playerVideo.currentTime = seekTime;
  setCurrentTime(seekTime);
}

/**
 * Update progress bar
 * @param {number} currentTime - Current time in seconds
 */
function updateProgressBar(currentTime) {
  const duration = playerVideo.duration;
  if (duration) {
    const percent = (currentTime / duration) * 100;
    progressFill.style.width = `${percent}%`;
  }
}

/**
 * Toggle volume mute/unmute
 */
function toggleVolume() {
  if (playerVideo.muted) {
    playerVideo.muted = false;
    volumeSlider.value = getVolume() || 0.8;
  } else {
    // Store current volume before muting
    setVolume(playerVideo.volume);
    playerVideo.muted = true;
    volumeSlider.value = 0;
  }
  updateVolumeIcon(playerVideo.muted ? 0 : playerVideo.volume);
}

/**
 * Handle volume slider change
 * @param {Event} e - Input/change event
 */
function handleVolumeChange(e) {
  const volume = parseFloat(e.target.value);
  playerVideo.volume = volume;
  playerVideo.muted = volume === 0;
  setVolume(volume);
  updateVolumeIcon(volume);
  volumeValue.textContent = `${Math.round(volume * 100)}%`;
}

/**
 * Update volume icon based on volume level
 * @param {number} volume - Volume level (0-1)
 */
function updateVolumeIcon(volume) {
  if (volume === 0 || playerVideo.muted) {
    volumeBtn.innerHTML = '🔇'; // Mute
  } else if (volume < 0.3) {
    volumeBtn.innerHTML = '🔈'; // Low
  } else if (volume < 0.7) {
    volumeBtn.innerHTML = '🔉'; // Medium
  } else {
    volumeBtn.innerHTML = '🔊'; // High
  }
}

/**
 * Toggle quality options dropdown
 */
function toggleQualityOptions() {
  qualityOptions.classList.toggle('show');
}

/**
 * Handle quality selection
 * @param {Event} e - Click event
 */
function handleQualitySelect(e) {
  const option = e.target.closest('[data-quality]');
  if (!option) return;

  const quality = option.getAttribute('data-quality');
  setQuality(quality);
  qualityBtn.textContent = quality.toUpperCase();
  qualityOptions.classList.remove('show');
  // In a real implementation, we would change the video source based on quality
}

/**
 * Toggle fullscreen
 */
function toggleFullscreen() {
  if (!isFullscreen) {
    enterFullscreen();
  } else {
    exitFullscreen();
  }
}

/**
 * Enter fullscreen mode
 */
function enterFullscreen() {
  if (playerContainer.requestFullscreen) {
    playerContainer.requestFullscreen();
  } else if (playerContainer.webkitRequestFullscreen) { /* Safari */
    playerContainer.webkitRequestFullscreen();
  } else if (playerContainer.msRequestFullscreen) { /* IE11 */
    playerContainer.msRequestFullscreen();
  }
  isFullscreen = true;
}

/**
 * Exit fullscreen mode
 */
function exitFullscreen() {
  if (document.exitFullscreen) {
    document.exitFullscreen();
  } else if (document.webkitExitFullscreen) { /* Safari */
    document.webkitExitFullscreen();
  } else if (document.msExitFullscreen) { /* IE11 */
    document.msExitFullscreen();
  }
  isFullscreen = false;
}

/**
 * Toggle mini player
 */
function toggleMiniPlayer() {
  isMiniPlayer = !isMiniPlayer;
  playerContainer.classList.toggle('mini-player', isMiniPlayer);
  // Adjust player size for mini player
}

/**
 * Handle authentication changes (e.g., user plan changes)
 */
function handleAuthChange() {
  const user = getUser();
  const canWatchPremium = user && user.tipo_plano === 'premium';

  if (currentEpisode.premium_only && !canWatchPremium) {
    // User no longer has access to this content
    showError('Seu acesso a este episodio foi revogado');
    pauseVideo();
  }
}

/**
 * Handle keyboard shortcuts
 * @param {Event} e - Keyboard event
 */
function handleKeyboardShortcuts(e) {
  // Space bar - play/pause
  if (e.code === 'Space' && e.target === document.body) {
    e.preventDefault();
    togglePlayPause();
  }

  // Left/Right arrow - seek backward/forward 10 seconds
  if (e.code === 'ArrowLeft' || e.code === 'ArrowRight') {
    e.preventDefault();
    const seekAmount = 10; // seconds
    const newTime = playerVideo.currentTime + (e.code === 'ArrowLeft' ? -seekAmount : seekAmount);
    playerVideo.currentTime = Math.max(0, Math.min(newTime, playerVideo.duration || 0));
    setCurrentTime(playerVideo.currentTime);
  }

  // Up/Down arrow - volume up/down
  if (e.code === 'ArrowUp' || e.code === 'ArrowDown') {
    e.preventDefault();
    const volumeChange = 0.1; // 10%
    let newVolume = playerVideo.volume + (e.code === 'ArrowUp' ? volumeChange : -volumeChange);
    newVolume = Math.max(0, Math.min(1, newVolume));
    playerVideo.volume = newVolume;
    playerVideo.muted = newVolume === 0;
    setVolume(newVolume);
    updateVolumeIcon(newVolume);
    volumeSlider.value = newVolume;
    volumeValue.textContent = `${Math.round(newVolume * 100)}%`;
  }

  // M - mute/unmute
  if (e.code === 'KeyM') {
    e.preventDefault();
    toggleVolume();
  }

  // F - fullscreen
  if (e.code === 'KeyF') {
    e.preventDefault();
    toggleFullscreen();
  }

  // Escape - exit fullscreen or mini player
  if (e.code === 'Escape') {
    if (isFullscreen) {
      exitFullscreen();
    } else if (isMiniPlayer) {
      toggleMiniPlayer();
    }
  }
}

/**
 * Update play/pause button based on state
 * @param {boolean} isPlaying - Whether video is currently playing
 */
function updatePlayPauseButton(isPlaying) {
  if (isPlaying) {
    playPauseBtn.innerHTML = '⏸️'; // Pause icon
  } else {
    playPauseBtn.innerHTML = '▶️'; // Play icon
  }
}

/**
 * Format time in seconds to MM:SS or HH:MM:SS
 * @param {number} seconds - Time in seconds
 * @returns {string} Formatted time string
 */
function formatTime(seconds) {
  if (isNaN(seconds) || seconds < 0) return '00:00';

  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);

  if (hours > 0) {
    return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  } else {
    return `${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }
}

/**
 * Show loading indicator
 */
function showLoading() {
  if (loadingIndicator) loadingIndicator.style.display = 'block';
}

/**
 * Hide loading indicator
 */
function hideLoading() {
  if (loadingIndicator) loadingIndicator.style.display = 'none';
}

/**
 * Show error message
 * @param {string} message - Error message to show
 */
function showError(message) {
  if (errorMessage) {
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
  }
}

/**
 * Escape HTML to prevent XSS
 * @param {string} str - String to escape
 * @returns {string} Escaped string
 */
function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', initPlayerPage);