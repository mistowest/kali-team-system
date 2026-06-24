// Player Store
// Manages player state using CustomEvent for pub/sub

let currentEpisode = null;
let playingState = false;
let currentTime = 0;
let volume = 0.8;
let quality = 'auto'; // auto, 720p, 480p, 360p

// Event types
export const PLAYER_EVENTS = {
  EPISODE_LOADED: 'player:episodeLoaded',
  PLAY: 'player:play',
  PAUSE: 'player:pause',
  TIME_UPDATE: 'player:timeUpdate',
  VOLUME_CHANGE: 'player:volumeChange',
  QUALITY_CHANGE: 'player:qualityChange',
  ENDED: 'player:ended'
};

/**
 * Set current episode
 * @param {Object} episode - Episode data
 */
export function setEpisode(episode) {
  currentEpisode = episode;
  currentTime = 0;
  playingState = false;

  document.dispatchEvent(new CustomEvent(PLAYER_EVENTS.EPISODE_LOADED, {
    detail: { episode: currentEpisode }
  }));
}

/**
 * Get current episode
 * @returns {Object|null} Current episode data
 */
export function getEpisode() {
  return currentEpisode;
}

/**
 * Set play state
 * @param {boolean} playing - True if playing
 */
export function setPlaying(playing) {
  playingState = playing;

  if (playingState) {
    document.dispatchEvent(new CustomEvent(PLAYER_EVENTS.PLAY, {
      detail: { currentTime }
    }));
  } else {
    document.dispatchEvent(new CustomEvent(PLAYER_EVENTS.PAUSE, {
      detail: { currentTime }
    }));
  }
}

/**
 * Get play state
 * @returns {boolean} True if playing
 */
export function isPlaying() {
  return playingState;
}

/**
 * Set current playback time
 * @param {number} time - Time in seconds
 */
export function setCurrentTime(time) {
  currentTime = time;
  document.dispatchEvent(new CustomEvent(PLAYER_EVENTS.TIME_UPDATE, {
    detail: { currentTime }
  }));
}

/**
 * Get current playback time
 * @returns {number} Current time in seconds
 */
export function getCurrentTime() {
  return currentTime;
}

/**
 * Set volume
 * @param {number} vol - Volume level (0-1)
 */
export function setVolume(vol) {
  volume = Math.max(0, Math.min(1, vol));
  document.dispatchEvent(new CustomEvent(PLAYER_EVENTS.VOLUME_CHANGE, {
    detail: { volume }
  }));
}

/**
 * Get volume
 * @returns {number} Volume level (0-1)
 */
export function getVolume() {
  return volume;
}

/**
 * Set playback quality
 * @param {string} qual - Quality level
 */
export function setQuality(qual) {
  quality = qual;
  document.dispatchEvent(new CustomEvent(PLAYER_EVENTS.QUALITY_CHANGE, {
    detail: { quality }
  }));
}

/**
 * Get playback quality
 * @returns {string} Current quality
 */
export function getQuality() {
  return quality;
}

/**
 * Handle video ended
 */
export function handleEnded() {
  playingState = false;
  document.dispatchEvent(new CustomEvent(PLAYER_EVENTS.ENDED, {
    detail: { currentTime }
  }));
}

/**
 * Subscribe to player state changes
 * @param {string} eventType - One of PLAYER_EVENTS
 * @param {Function} callback - Callback function
 * @returns {Function} Unsubscribe function
 */
export function onPlayerChange(eventType, callback) {
  const handler = (e) => callback(e.detail);
  document.addEventListener(eventType, handler);

  // Return unsubscribe function
  return () => {
    document.removeEventListener(eventType, handler);
  };
}

/**
 * Reset player state
 */
export function resetPlayer() {
  currentEpisode = null;
  playingState = false;
  currentTime = 0;
  volume = 0.8;
  quality = 'auto';

  document.dispatchEvent(new CustomEvent(PLAYER_EVENTS.EPISODE_LOADED, {
    detail: { episode: null }
  }));
}