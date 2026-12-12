const video = document.getElementById("recording");
const message = document.getElementById("status");
const source = "video/review.m3u8";
function failed() {
  message.textContent = "Playback failed. Try the playlist link or the MP4 included in the course submission.";
}
video.addEventListener("loadedmetadata", () => { message.textContent = "Ready to play."; });
video.addEventListener("playing", () => { message.textContent = ""; });
video.addEventListener("error", failed);
if (video.canPlayType("application/vnd.apple.mpegurl")) {
  video.src = source;
} else if (window.Hls && Hls.isSupported()) {
  const stream = new Hls();
  stream.loadSource(source);
  stream.attachMedia(video);
  stream.on(Hls.Events.ERROR, (_, event) => {
    if (event.fatal) failed();
  });
} else {
  failed();
}
for (const button of document.querySelectorAll("[data-time]")) {
  button.addEventListener("click", () => {
    video.currentTime = Number(button.dataset.time);
    video.play().catch(() => { message.textContent = "Press Play to start this chapter."; });
  });
}
