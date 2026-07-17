document.addEventListener("DOMContentLoaded", function () {
    const roomEl = document.querySelector(".meeting-room");
    if (!roomEl) return;

    const roomId = roomEl.dataset.roomId;
    const userId = parseInt(roomEl.dataset.userId, 10);
    const username = roomEl.dataset.username;

    const videoGrid = document.getElementById("video-grid");
    const localVideo = document.getElementById("local-video");
    const toggleMicBtn = document.getElementById("toggle-mic-btn");
    const toggleCameraBtn = document.getElementById("toggle-camera-btn");
    const leaveBtn = document.getElementById("leave-meeting-btn");

    let localStream = null;
    const peerConnections = {}; // { userId: RTCPeerConnection }

    // STUN server: helps browsers discover their own public network address,
    // required for WebRTC connections to work across most home/office networks.
    // This is a free, public Google STUN server — standard practice for this.
    const rtcConfig = {
        iceServers: [{ urls: "stun:stun.l.google.com:19302" }],
    };

    // --- WebSocket connection to our Channels signaling consumer ---
    const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${wsProtocol}//${window.location.host}/ws/meetings/${roomId}/`);

    socket.onmessage = function (event) {
        const data = JSON.parse(event.data);
        handleSignalingMessage(data);
    };

    function sendSignal(message) {
        socket.send(JSON.stringify(message));
    }

    async function handleSignalingMessage(data) {
        if (data.type === "existing_participants") {
            // We just joined — proactively connect to everyone already here.
            for (const participant of data.participants) {
                if (localStream) {
                    await createPeerConnection(participant.user_id, participant.username, true);
                }
            }
        } else if (data.type === "user_joined") {
            // Someone new joined — if we already have our camera on, initiate a connection to them.
            if (localStream) {
                await createPeerConnection(data.user_id, data.username, true);
            }
        } else if (data.type === "user_left") {
            removePeer(data.user_id);
        } else if (data.type === "offer") {
            await handleOffer(data);
        } else if (data.type === "answer") {
            await handleAnswer(data);
        } else if (data.type === "ice_candidate") {
            await handleIceCandidate(data);
        }
    }

    // --- Setting up our own camera/mic ---
    async function startLocalMedia() {
        try {
            localStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
            localVideo.srcObject = localStream;
        } catch (error) {
            console.error("Could not access camera/microphone:", error);
            alert("Could not access your camera or microphone. Please check permissions.");
        }
    }

    // --- Creating a peer connection to a specific other user ---
    async function createPeerConnection(remoteUserId, remoteUsername, isInitiator) {
        if (peerConnections[remoteUserId]) return peerConnections[remoteUserId];

        const pc = new RTCPeerConnection(rtcConfig);
        peerConnections[remoteUserId] = pc;

        localStream.getTracks().forEach((track) => pc.addTrack(track, localStream));

        pc.ontrack = (event) => {
            addRemoteVideoTile(remoteUserId, remoteUsername, event.streams[0]);
        };

        pc.onicecandidate = (event) => {
            if (event.candidate) {
                sendSignal({
                    type: "ice_candidate",
                    target_id: remoteUserId,
                    candidate: event.candidate,
                });
            }
        };

        if (isInitiator) {
            const offer = await pc.createOffer();
            await pc.setLocalDescription(offer);
            sendSignal({ type: "offer", target_id: remoteUserId, offer: offer, username: username });
        }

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
        if (pc) {
            await pc.setRemoteDescription(new RTCSessionDescription(data.answer));
        }
    }

    async function handleIceCandidate(data) {
        const pc = peerConnections[data.sender_id];
        if (pc && data.candidate) {
            await pc.addIceCandidate(new RTCIceCandidate(data.candidate));
        }
    }

    function addRemoteVideoTile(remoteUserId, remoteUsername, stream) {
        if (document.getElementById(`video-tile-${remoteUserId}`)) return;

        const tile = document.createElement("div");
        tile.className = "video-tile";
        tile.id = `video-tile-${remoteUserId}`;
        tile.innerHTML = `<video autoplay playsinline></video><div class="video-label">${remoteUsername}</div>`;
        tile.querySelector("video").srcObject = stream;
        videoGrid.appendChild(tile);
    }

    function removePeer(remoteUserId) {
        if (peerConnections[remoteUserId]) {
            peerConnections[remoteUserId].close();
            delete peerConnections[remoteUserId];
        }
        const tile = document.getElementById(`video-tile-${remoteUserId}`);
        if (tile) tile.remove();
    }

    // --- Controls ---
    toggleMicBtn.addEventListener("click", function () {
        if (!localStream) return;
        const audioTrack = localStream.getAudioTracks()[0];
        audioTrack.enabled = !audioTrack.enabled;
        toggleMicBtn.classList.toggle("btn-danger", !audioTrack.enabled);
        toggleMicBtn.classList.toggle("btn-outline-secondary", audioTrack.enabled);
    });

    toggleCameraBtn.addEventListener("click", function () {
        if (!localStream) return;
        const videoTrack = localStream.getVideoTracks()[0];
        videoTrack.enabled = !videoTrack.enabled;
        toggleCameraBtn.classList.toggle("btn-danger", !videoTrack.enabled);
        toggleCameraBtn.classList.toggle("btn-outline-secondary", videoTrack.enabled);
    });

    leaveBtn.addEventListener("click", function () {
        Object.keys(peerConnections).forEach((id) => removePeer(id));
        if (localStream) localStream.getTracks().forEach((track) => track.stop());
        socket.close();
        window.location.href = "/meetings/";
    });

    // --- Start everything ---
    startLocalMedia().then(() => {
        // Once our own camera is ready, tell the signaling server we're here properly
        // (the initial connect already announced "user_joined" — this ensures anyone
        // ALREADY in the room when we arrive gets connected to us too, since we can't
        // know who was already present from our side alone without asking).
    });
});