document.addEventListener("DOMContentLoaded", function () {
    const roomEl = document.querySelector(".meeting-room");
    if (!roomEl) return;

    const roomId = roomEl.dataset.roomId;
    const username = (roomEl.dataset.username || "").trim() || "Participant";
    const myAvatarUrl = roomEl.dataset.avatarUrl;

    const videoGrid = document.getElementById("video-grid");
    const videoStage = document.getElementById("video-stage");
    const videoFilmstrip = document.getElementById("video-filmstrip");
    const rawVideo = document.getElementById("local-video-raw");
    const localCanvas = document.getElementById("local-canvas");
    const localCtx = localCanvas.getContext("2d");
    const maskCanvas = document.createElement("canvas");
    const maskCtx = maskCanvas.getContext("2d", { willReadFrequently: true });
    const blurCanvas = document.createElement("canvas");
    const blurCtx = blurCanvas.getContext("2d", { willReadFrequently: true });
    const localTile = document.getElementById("local-video-tile");
    const localAvatarOverlay = document.getElementById("local-avatar-overlay");

    // --- Google Meet style layout: one tile "on stage" (large), rest in a filmstrip ---
    let pinnedTileId = null; // "local" | remoteUserId string | null (= auto)

    function getMeetingTileEl(tileId) {
        return tileId === "local" ? localTile : document.getElementById(`video-tile-${tileId}`);
    }

    function makeTilePinnable(tileEl, tileId) {
        tileEl.addEventListener("click", () => {
            pinnedTileId = (pinnedTileId === tileId) ? null : tileId;
            layoutMeetingTiles();
        });
    }

    function layoutMeetingTiles() {
        if (!videoStage || !videoFilmstrip) return;

        const remoteIds = Array.from(videoGrid.querySelectorAll('.video-tile[id^="video-tile-"]'))
            .map((el) => el.id.replace("video-tile-", ""));

        let activeId = pinnedTileId;
        if (isScreenSharing) {
            activeId = "local"; // your shared screen always takes the spotlight
        }

        const useSpotlight = !!activeId;
        videoStage.classList.toggle("spotlight-mode", useSpotlight);

        if (!useSpotlight) {
            // Default Google-Meet-style view: everyone as equal tiles in the grid
            [localTile, ...remoteIds.map((id) => getMeetingTileEl(id))].forEach((el) => {
                if (el && el.parentElement !== videoStage) {
                    videoStage.appendChild(el);
                }
            });
            return;
        }

        if (activeId !== "local" && !remoteIds.includes(activeId)) {
            activeId = remoteIds.length > 0 ? remoteIds[0] : "local";
        }

        const stageTile = getMeetingTileEl(activeId);
        if (stageTile && stageTile.parentElement !== videoStage) {
            videoStage.appendChild(stageTile);
        }

        ["local", ...remoteIds].forEach((id) => {
            if (id === activeId) return;
            const el = getMeetingTileEl(id);
            if (el && el.parentElement !== videoFilmstrip) {
                videoFilmstrip.appendChild(el);
            }
        });
    }

    makeTilePinnable(localTile, "local");

    const toggleMicBtn = document.getElementById("toggle-mic-btn");
    const toggleCameraBtn = document.getElementById("toggle-camera-btn");
    const toggleBlurBtn = document.getElementById("toggle-blur-btn");
    const toggleScreenShareBtn = document.getElementById("toggle-screenshare-btn");
    const leaveBtn = document.getElementById("leave-meeting-btn");

    if (!navigator.mediaDevices.getDisplayMedia) {
        toggleScreenShareBtn.style.display = "none";
    }

    if (localAvatarOverlay) localAvatarOverlay.src = myAvatarUrl;

    let rawStream = null;       // original camera+mic
    let processedStream = null; // what we actually send over WebRTC (canvas + audio)
    let blurEnabled = false;
    let currentFilter = "none";
    const peerConnections = {};
    const participantAvatars = {}; // user_id -> avatar_url, for remote tiles

    // --- Screen sharing state ---
    let screenStream = null;
    let isScreenSharing = false;

    let resolveMediaReady;
    const mediaReadyPromise = new Promise((resolve) => { resolveMediaReady = resolve; });

    // --- MediaPipe Selfie Segmentation setup ---
    const selfieSegmentation = new SelfieSegmentation({
        locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/selfie_segmentation/${file}`,
    });
    selfieSegmentation.setOptions({ modelSelection: 1 });

    let latestSegmentationMask = null;
    selfieSegmentation.onResults((results) => {
        latestSegmentationMask = results.segmentationMask;
    });

    function applyPixelFilter(ctx, width, height, filterName) {
        if (filterName === "none") return;
        const imageData = ctx.getImageData(0, 0, width, height);
        const data = imageData.data;
        const clamp = (v) => v < 0 ? 0 : v > 255 ? 255 : v;

        for (let i = 0; i < data.length; i += 4) {
            let r = data[i], g = data[i + 1], b = data[i + 2];
            switch (filterName) {
                case "grayscale": {
                    const avg = 0.299 * r + 0.587 * g + 0.114 * b;
                    r = g = b = avg;
                    break;
                }
                case "warm":
                    r = clamp(r * 1.15);
                    b = clamp(b * 0.85);
                    break;
                case "cool":
                    b = clamp(b * 1.15);
                    r = clamp(r * 0.85);
                    break;
                case "bright":
                    r = clamp(r * 1.3);
                    g = clamp(g * 1.3);
                    b = clamp(b * 1.3);
                    break;
                case "contrast": {
                    const factor = 1.4;
                    r = clamp((r - 128) * factor + 128);
                    g = clamp((g - 128) * factor + 128);
                    b = clamp((b - 128) * factor + 128);
                    break;
                }
            }
            data[i] = r; data[i + 1] = g; data[i + 2] = b;
        }
        ctx.putImageData(imageData, 0, 0);
    }

    async function drawFrame() {
        try {
        if (rawVideo.readyState >= 2 && rawVideo.videoWidth > 0) {
            const targetW = 640, targetH = 360;
            if (localCanvas.width !== targetW || localCanvas.height !== targetH) {
                localCanvas.width = targetW;
                localCanvas.height = targetH;
            }

            const vw = rawVideo.videoWidth, vh = rawVideo.videoHeight;
            const srcAspect = vw / vh;
            const dstAspect = targetW / targetH;
            let sx, sy, sw, sh;
            if (srcAspect > dstAspect) {
                sh = vh;
                sw = vh * dstAspect;
                sx = (vw - sw) / 2;
                sy = 0;
            } else {
                sw = vw;
                sh = vw / dstAspect;
                sx = 0;
                sy = (vh - sh) / 2;
            }

            if (blurEnabled) {
                await selfieSegmentation.send({ image: rawVideo });
            }

            if (blurEnabled && latestSegmentationMask) {
                maskCanvas.width = targetW;
                maskCanvas.height = targetH;
                maskCtx.drawImage(latestSegmentationMask, sx, sy, sw, sh, 0, 0, targetW, targetH);
                const maskData = maskCtx.getImageData(0, 0, targetW, targetH).data;

                blurCanvas.width = targetW;
                blurCanvas.height = targetH;
                blurCtx.filter = "blur(12px)";
                blurCtx.drawImage(rawVideo, sx, sy, sw, sh, 0, 0, targetW, targetH);
                blurCtx.filter = "none";
                const blurData = blurCtx.getImageData(0, 0, targetW, targetH).data;

                localCtx.drawImage(rawVideo, sx, sy, sw, sh, 0, 0, targetW, targetH);
                const sharpFrame = localCtx.getImageData(0, 0, targetW, targetH);
                const sd = sharpFrame.data;

                for (let i = 0; i < sd.length; i += 4) {
                    const alpha = maskData[i] / 255;
                    sd[i]     = sd[i]     * alpha + blurData[i]     * (1 - alpha);
                    sd[i + 1] = sd[i + 1] * alpha + blurData[i + 1] * (1 - alpha);
                    sd[i + 2] = sd[i + 2] * alpha + blurData[i + 2] * (1 - alpha);
                }
                localCtx.putImageData(sharpFrame, 0, 0);
            } else {
                localCtx.drawImage(rawVideo, sx, sy, sw, sh, 0, 0, targetW, targetH);
            }

            if (currentFilter !== "none") {
                applyPixelFilter(localCtx, targetW, targetH, currentFilter);
            }
        }
        } catch (error) {
            console.error("drawFrame error:", error);
        } finally {
            requestAnimationFrame(drawFrame);
        }
    }

    function getCsrfToken() {
        const cookies = document.cookie.split(";");
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith("csrftoken=")) return cookie.substring("csrftoken=".length);
        }
        return "";
    }

    const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${wsProtocol}//${window.location.host}/ws/meetings/${roomId}/`);

    socket.onmessage = function (event) {
        handleSignalingMessage(JSON.parse(event.data));
    };

    function sendSignal(message) {
        socket.send(JSON.stringify(message));
    }

    const rtcConfig = {
        iceServers: [
            { urls: "stun:stun.l.google.com:19302" },
            {
                urls: [
                    "turn:openrelay.metered.ca:80",
                    "turn:openrelay.metered.ca:80?transport=tcp",
                    "turn:openrelay.metered.ca:443",
                    "turn:openrelay.metered.ca:443?transport=tcp"
                ],
                username: "openrelayproject",
                credential: "openrelayproject"
            }
        ]
    };

    async function handleSignalingMessage(data) {
        if (data.type === "existing_participants") {
            for (const participant of data.participants) {
                participantAvatars[participant.user_id] = participant.avatar_url;
                await createPeerConnection(participant.user_id, participant.username, true);
            }
        } else if (data.type === "user_joined") {
            participantAvatars[data.user_id] = data.avatar_url;
            // Only the newcomer initiates (existing participants just wait for the offer)
            // to avoid the offer/offer glare condition.
        } else if (data.type === "user_left") {
            removePeer(data.user_id);
        } else if (data.type === "offer") {
            await handleOffer(data);
        } else if (data.type === "answer") {
            await handleAnswer(data);
        } else if (data.type === "ice_candidate") {
            await handleIceCandidate(data);
        } else if (data.type === "mic_state") {
            setRemoteMicState(data.sender_id, data.enabled);
        } else if (data.type === "camera_state") {
            setRemoteCameraState(data.sender_id, data.enabled);
        }
    }

    async function startLocalMedia() {
        try {
            rawStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
            rawVideo.srcObject = rawStream;
            await rawVideo.play();

            drawFrame();

            const canvasStream = localCanvas.captureStream(30);
            const audioTrack = rawStream.getAudioTracks()[0];
            processedStream = new MediaStream([...canvasStream.getVideoTracks(), audioTrack]);

            resolveMediaReady();
        } catch (error) {
            console.error("Could not access camera/microphone:", error);
            alert("Could not access your camera or microphone. Please check permissions.");
        }
    }

    function getCurrentVideoTrack() {
        return isScreenSharing && screenStream
            ? screenStream.getVideoTracks()[0]
            : processedStream.getVideoTracks()[0];
    }

    async function createPeerConnection(remoteUserId, remoteUsername, isInitiator) {
        if (peerConnections[remoteUserId]) return peerConnections[remoteUserId];

        await mediaReadyPromise;

        const pc = new RTCPeerConnection(rtcConfig);
        peerConnections[remoteUserId] = pc;

        pc.addTrack(getCurrentVideoTrack(), processedStream);
        pc.addTrack(processedStream.getAudioTracks()[0], processedStream);

        pc.ontrack = (event) => addRemoteVideoTile(remoteUserId, remoteUsername, event.streams[0]);

        pc.onicecandidate = (event) => {
            if (event.candidate) {
                sendSignal({ type: "ice_candidate", target_id: remoteUserId, candidate: event.candidate });
            }
        };

        pc.oniceconnectionstatechange = () => {
            console.log(`ICE state (${remoteUserId}):`, pc.iceConnectionState);
        };

        if (isInitiator) {
            const offer = await pc.createOffer();
            await pc.setLocalDescription(offer);
            sendSignal({ type: "offer", target_id: remoteUserId, offer: offer, username: username });
        }

        sendSignal({
            type: "mic_state",
            target_id: remoteUserId,
            enabled: rawStream ? rawStream.getAudioTracks()[0].enabled : true,
        });
        sendSignal({
            type: "camera_state",
            target_id: remoteUserId,
            enabled: rawStream ? rawStream.getVideoTracks()[0].enabled : true,
        });

        return pc;
    }

    async function handleOffer(data) {
        const pc = await createPeerConnection(data.sender_id, data.username, false);
        await pc.setRemoteDescription(new RTCSessionDescription(data.offer));
        const answer = await pc.createAnswer();
        await pc.setLocalDescription(answer);
        sendSignal({ type: "answer", target_id: data.sender_id, answer: answer });
    }

    async function handleAnswer(data) {
        const pc = peerConnections[data.sender_id];
        if (pc) await pc.setRemoteDescription(new RTCSessionDescription(data.answer));
    }

    async function handleIceCandidate(data) {
        const pc = peerConnections[data.sender_id];
        if (pc && data.candidate) await pc.addIceCandidate(new RTCIceCandidate(data.candidate));
    }

    // Some mobile browsers block autoplay entirely for a video carrying live
    // audio, unless triggered by a direct tap — the video then silently never
    // starts (shows as black). Fallback: try playing normally; if blocked,
    // start muted (autoplay-with-no-sound is universally allowed) and unmute
    // on the next tap anywhere on the page.
    function playRemoteVideo(videoEl) {
        videoEl.play().catch(() => {
            videoEl.muted = true;
            videoEl.play().catch(() => {});
            const unmuteOnTap = () => {
                videoEl.muted = false;
                document.removeEventListener("click", unmuteOnTap);
                document.removeEventListener("touchend", unmuteOnTap);
            };
            document.addEventListener("click", unmuteOnTap, { once: true });
            document.addEventListener("touchend", unmuteOnTap, { once: true });
        });
    }

    function addRemoteVideoTile(remoteUserId, remoteUsername, stream) {
        if (document.getElementById(`video-tile-${remoteUserId}`)) return;
        const tile = document.createElement("div");
        tile.className = "video-tile";
        tile.id = `video-tile-${remoteUserId}`;
        const avatarUrl = participantAvatars[remoteUserId] || "/static/images/default-avatar.png";
        const displayName = (remoteUsername || "").trim() || "Participant";
        tile.innerHTML = `
            <video autoplay playsinline></video>
            <img class="video-avatar-overlay" src="${avatarUrl}" alt="">
            <div class="mic-off-badge"><i class="fa-solid fa-microphone-slash"></i></div>
            <div class="video-label">${displayName}</div>
        `;
        const videoEl = tile.querySelector("video");
        videoEl.srcObject = stream;
        videoGrid.appendChild(tile);
        playRemoteVideo(videoEl);
        makeTilePinnable(tile, String(remoteUserId));
        layoutMeetingTiles();
    }

    function setRemoteMicState(senderId, enabled) {
        const tile = document.getElementById(`video-tile-${senderId}`);
        if (tile) tile.classList.toggle("mic-muted", !enabled);
    }

    function setRemoteCameraState(senderId, enabled) {
        const tile = document.getElementById(`video-tile-${senderId}`);
        if (tile) tile.classList.toggle("camera-off", !enabled);
    }

    function removePeer(remoteUserId) {
        if (peerConnections[remoteUserId]) {
            peerConnections[remoteUserId].close();
            delete peerConnections[remoteUserId];
        }
        const tile = document.getElementById(`video-tile-${remoteUserId}`);
        if (tile) tile.remove();
        delete participantAvatars[remoteUserId];
        if (pinnedTileId === String(remoteUserId)) pinnedTileId = null;
        layoutMeetingTiles();
    }

    // --- Screen sharing ---
    async function startScreenShare() {
        try {
            screenStream = await navigator.mediaDevices.getDisplayMedia({ video: true });
            const screenTrack = screenStream.getVideoTracks()[0];

            Object.values(peerConnections).forEach((pc) => {
                const sender = pc.getSenders().find((s) => s.track && s.track.kind === "video");
                if (sender) sender.replaceTrack(screenTrack);
            });

            isScreenSharing = true;
            layoutMeetingTiles();
            toggleScreenShareBtn.classList.add("btn-primary");
            toggleScreenShareBtn.classList.remove("btn-outline-secondary");

            screenTrack.onended = () => stopScreenShare();
        } catch (error) {
            console.error("Could not start screen share:", error);
        }
    }

    function stopScreenShare() {
        if (screenStream) {
            screenStream.getTracks().forEach((track) => track.stop());
            screenStream = null;
        }
        const cameraTrack = processedStream.getVideoTracks()[0];
        Object.values(peerConnections).forEach((pc) => {
            const sender = pc.getSenders().find((s) => s.track && s.track.kind === "video");
            if (sender) sender.replaceTrack(cameraTrack);
        });
        isScreenSharing = false;
        layoutMeetingTiles();
        toggleScreenShareBtn.classList.remove("btn-primary");
        toggleScreenShareBtn.classList.add("btn-outline-secondary");
    }

    toggleScreenShareBtn.addEventListener("click", function () {
        if (isScreenSharing) {
            stopScreenShare();
        } else {
            startScreenShare();
        }
    });

    function broadcastMyState(type, enabled) {
        Object.keys(peerConnections).forEach((remoteUserId) => {
            sendSignal({ type: type, target_id: Number(remoteUserId), enabled: enabled });
        });
    }

    // --- Controls ---
    toggleMicBtn.addEventListener("click", function () {
        if (!rawStream) return;
        const track = rawStream.getAudioTracks()[0];
        track.enabled = !track.enabled;
        toggleMicBtn.classList.toggle("btn-danger", !track.enabled);
        toggleMicBtn.classList.toggle("btn-outline-secondary", track.enabled);
        localTile.classList.toggle("mic-muted", !track.enabled);
        broadcastMyState("mic_state", track.enabled);
    });

    toggleCameraBtn.addEventListener("click", function () {
        if (!rawStream) return;
        const track = rawStream.getVideoTracks()[0];
        track.enabled = !track.enabled;
        toggleCameraBtn.classList.toggle("btn-danger", !track.enabled);
        toggleCameraBtn.classList.toggle("btn-outline-secondary", track.enabled);
        localTile.classList.toggle("camera-off", !track.enabled);
        broadcastMyState("camera_state", track.enabled);
    });

    toggleBlurBtn.addEventListener("click", function () {
        blurEnabled = !blurEnabled;
        toggleBlurBtn.classList.toggle("btn-primary", blurEnabled);
        toggleBlurBtn.classList.toggle("btn-outline-secondary", !blurEnabled);
    });

    document.querySelectorAll(".filter-option").forEach((el) => {
        el.addEventListener("click", function (e) {
            e.preventDefault();
            currentFilter = this.dataset.filter;
        });
    });

    leaveBtn.addEventListener("click", function () {
        if (screenStream) screenStream.getTracks().forEach((track) => track.stop());
        Object.keys(peerConnections).forEach((id) => removePeer(id));
        if (rawStream) rawStream.getTracks().forEach((track) => track.stop());
        socket.close();
        window.location.href = "/meetings/";
    });

    layoutMeetingTiles();
    startLocalMedia();
});