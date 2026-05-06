/**
 * Fall Detection System — Detection Page JS
 * Handles SSE streaming with:
 *   - Live frame preview (base64 → <img>)
 *   - Real-time side stats update
 *   - Fall alert banner injection
 *   - Output video player reveal
 *   - Web Audio alarm on fall
 */

document.addEventListener('DOMContentLoaded', function () {
    initUploadForm();
    initDetectionStream();
});


/* ────────────────────────────────────────────────────────────────
   Upload form — drag & drop
──────────────────────────────────────────────────────────────── */
function initUploadForm() {
    var zone      = document.getElementById('upload-zone');
    var fileInput = document.getElementById('video-input');
    var fileLabel = document.getElementById('file-name');

    if (!zone || !fileInput) return;

    ['dragenter', 'dragover'].forEach(function (ev) {
        zone.addEventListener(ev, function (e) {
            e.preventDefault(); e.stopPropagation();
            zone.classList.add('drag-over');
        });
    });
    ['dragleave', 'drop'].forEach(function (ev) {
        zone.addEventListener(ev, function (e) {
            e.preventDefault(); e.stopPropagation();
            zone.classList.remove('drag-over');
        });
    });
    zone.addEventListener('drop', function (e) {
        var files = e.dataTransfer.files;
        if (files.length) { fileInput.files = files; showName(files[0]); }
    });
    fileInput.addEventListener('change', function () {
        if (this.files.length) showName(this.files[0]);
    });

    function showName(f) {
        if (!fileLabel) return;
        fileLabel.textContent = f.name + '  (' + (f.size / 1048576).toFixed(1) + ' MB)';
        fileLabel.style.display = 'block';
    }
}


/* ────────────────────────────────────────────────────────────────
   SSE stream handler
──────────────────────────────────────────────────────────────── */
function initDetectionStream() {
    var container = document.getElementById('detection-process');
    if (!container) return;
    var filename = container.dataset.filename;
    if (!filename) return;

    /* DOM refs */
    var progressBar  = document.getElementById('progress-bar');
    var progressPct  = document.getElementById('progress-pct');
    var progressMsg  = document.getElementById('progress-msg');
    var liveFrame    = document.getElementById('live-frame');
    var liveBadge    = document.getElementById('live-badge');
    var placeholder  = document.getElementById('preview-placeholder');
    var statusLog    = document.getElementById('status-log');
    var fallAlerts   = document.getElementById('fall-alerts-container');

    /* Side stat refs */
    var sFalls   = document.getElementById('s-falls');
    var sPersons = document.getElementById('s-persons');
    var sFrames  = document.getElementById('s-frames');
    var sPct     = document.getElementById('s-pct');

    /* Results refs */
    var resultsGrid = document.getElementById('results-grid');
    var rFalls      = document.getElementById('r-falls');
    var rFrames     = document.getElementById('r-frames');
    var rPersons    = document.getElementById('r-persons');

    /* Output video refs */
    var outputCard  = document.getElementById('output-video-card');
    var outputVideo = document.getElementById('output-video');
    var dlLink      = document.getElementById('download-link');

    var totalPersons = 0;

    /* Open SSE */
    var source = new EventSource('/detection/process/' + encodeURIComponent(filename));

    source.onmessage = function (ev) {
        try { handle(JSON.parse(ev.data)); }
        catch (e) { console.error('SSE parse error', e); }
    };

    source.onerror = function () {
        source.close();
        addLog('⚠ Connection closed.', 'info');
        if (liveBadge) liveBadge.style.display = 'none';
    };

    /* ── Event dispatcher ─────────────────────────────────────── */
    function handle(d) {
        switch (d.type) {

            case 'init':
                addLog('Started: ' + d.message, 'info');
                if (liveBadge) liveBadge.style.display = 'flex';
                break;

            case 'frame':
                /* Update live preview image */
                if (d.frame_b64 && liveFrame) {
                    if (placeholder) placeholder.style.display = 'none';
                    liveFrame.style.display = 'block';
                    liveFrame.src = 'data:image/jpeg;base64,' + d.frame_b64;
                }
                /* Update stats */
                setProgress(d.progress, d.message);
                if (sFalls)   sFalls.textContent   = d.fall_count;
                if (sPersons) sPersons.textContent = d.persons;
                if (sFrames)  sFrames.textContent  = d.frame;
                if (sPct)     sPct.textContent     = d.progress + '%';
                totalPersons += (d.persons || 0);
                break;

            case 'progress':
                setProgress(d.progress, d.message);
                if (sFalls)  sFalls.textContent  = d.fall_count;
                if (sFrames) sFrames.textContent = d.frame;
                if (sPct)    sPct.textContent    = d.progress + '%';
                break;

            case 'fall_detected':
                addLog('FALL: ' + d.message, 'fall');
                playAlarm();
                injectFallAlert(d);
                if (sFalls) sFalls.textContent = d.fall_count;
                break;

            case 'complete':
                setProgress(100, d.message);
                addLog('Complete: ' + d.message, 'ok');
                if (liveBadge) liveBadge.style.display = 'none';
                if (progressBar) {
                    progressBar.style.background = 'var(--success)';
                    progressBar.style.width = '100%';
                }

                /* Reveal results */
                if (resultsGrid) {
                    resultsGrid.style.display = 'grid';
                    if (rFalls)   rFalls.textContent   = d.falls_detected;
                    if (rFrames)  rFrames.textContent  = d.total_frames_processed;
                    if (rPersons) rPersons.textContent = d.persons_detected;
                }

                /* Show output video */
                if (d.out_filename && outputCard && outputVideo) {
                    var videoUrl = '/detection/video/' + encodeURIComponent(d.out_filename);
                    outputVideo.src = videoUrl;
                    outputCard.classList.add('visible');
                    outputVideo.load();
                    if (dlLink) {
                        dlLink.href = videoUrl;
                        dlLink.download = d.out_filename;
                    }
                }

                source.close();
                break;

            case 'error':
                addLog('Error: ' + d.message, 'fall');
                source.close();
                break;
        }
    }

    /* ── Helpers ─────────────────────────────────────────────── */
    function setProgress(pct, msg) {
        if (progressBar) progressBar.style.width = pct + '%';
        if (progressPct) progressPct.textContent  = pct + '%';
        if (progressMsg) progressMsg.textContent  = msg || '';
    }

    function addLog(text, cls) {
        if (!statusLog) return;
        var d = document.createElement('div');
        d.className = 'le ' + (cls || '');
        var ts = new Date().toLocaleTimeString();
        d.textContent = '[' + ts + '] ' + text;
        statusLog.appendChild(d);
        statusLog.scrollTop = statusLog.scrollHeight;
    }

    function injectFallAlert(data) {
        if (!fallAlerts) return;
        var el = document.createElement('div');
        el.className = 'fall-flash';
        el.innerHTML =
            '<div class="fi"><i data-lucide="alert-triangle"></i></div>' +
            '<div>' +
              '<h4>Fall Detected — ' + data.time_in_video + ' into video</h4>' +
              '<p>At ' + data.timestamp +
              (data.alert_sent ? ' &nbsp;<i data-lucide="check" style="width:14px;height:14px;"></i> SMS + call sent.' : ' &nbsp;<i data-lucide="alert-circle" style="width:14px;height:14px;"></i> Alerts not configured.') +
              '</p>' +
            '</div>';
        fallAlerts.appendChild(el);
        if (window.lucide) window.lucide.createIcons();
    }
}


/* ────────────────────────────────────────────────────────────────
   Web Audio alarm — repeating beeps for 15 seconds
──────────────────────────────────────────────────────────────── */
var _alarmCtx = null;
var _alarmTimer = null;

function playAlarm() {
    try {
        // Stop any previous alarm so we don't stack instances
        if (_alarmTimer) { clearInterval(_alarmTimer); _alarmTimer = null; }

        var AC = window.AudioContext || window.webkitAudioContext;
        if (!_alarmCtx || _alarmCtx.state === 'closed') {
            _alarmCtx = new AC();
        }
        // Browsers may suspend the context until a user gesture — try to resume.
        if (_alarmCtx.state === 'suspended' && _alarmCtx.resume) {
            _alarmCtx.resume();
        }

        var totalDuration = 15;     // seconds
        var interval = 0.4;          // seconds between beep starts
        var beepDuration = 0.22;     // seconds each beep lasts
        var startedAt = _alarmCtx.currentTime;

        function scheduleBeep(at) {
            var osc  = _alarmCtx.createOscillator();
            var gain = _alarmCtx.createGain();
            osc.type = 'square';
            osc.frequency.value = 880;
            // Quick attack/release envelope to avoid clicks and keep beeps distinct
            gain.gain.setValueAtTime(0.0001, at);
            gain.gain.exponentialRampToValueAtTime(0.3, at + 0.01);
            gain.gain.setValueAtTime(0.3, at + beepDuration - 0.02);
            gain.gain.exponentialRampToValueAtTime(0.0001, at + beepDuration);
            osc.connect(gain);
            gain.connect(_alarmCtx.destination);
            osc.start(at);
            osc.stop(at + beepDuration);
        }

        // Fire the first beep immediately, then repeat via setInterval so the
        // browser can't drop everything if it throttles a long pre-scheduled batch.
        scheduleBeep(_alarmCtx.currentTime);
        _alarmTimer = setInterval(function () {
            if (!_alarmCtx) return;
            var elapsed = _alarmCtx.currentTime - startedAt;
            if (elapsed >= totalDuration) {
                clearInterval(_alarmTimer);
                _alarmTimer = null;
                return;
            }
            scheduleBeep(_alarmCtx.currentTime);
        }, interval * 1000);
    } catch (e) {
        console.warn('Audio alarm error', e);
    }
}
