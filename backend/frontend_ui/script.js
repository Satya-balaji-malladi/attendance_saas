// Simple JS to handle API interaction
const video = document.getElementById('webcam');
const statusCard = document.getElementById('status-card');
const studentNameElem = document.getElementById('student-name');

async function setupCamera() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        video.srcObject = stream;
    } catch (err) {
        console.error("Error accessing webcam:", err);
        alert("Could not access webcam. Please ensure you have given permission.");
    }
}

function updateUI(studentName) {
    if (statusCard && studentNameElem) {
        studentNameElem.textContent = `Welcome, ${studentName}.`;
        statusCard.classList.remove('hidden');

        // Hide after 3 seconds
        setTimeout(() => {
            statusCard.classList.add('hidden');
        }, 3000);
    }
}

// Function to send frame to backend
async function captureAndRecognize() {
    if (!video.srcObject) return; // Wait for camera

    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);

    // Convert to blob
    canvas.toBlob(async (blob) => {
        if (!blob) return;

        const formData = new FormData();
        formData.append('file', blob);

        try {
            const response = await fetch('/api/recognize', { method: 'POST', body: formData });

            if (response.ok) {
                const result = await response.json();
                if (result.identified) {
                    updateUI(result.student_name);
                }
            } else {
                console.log("Recognition endpoint returned status:", response.status);
            }
        } catch (error) {
            console.error("Error connecting to backend:", error);
        }
    }, 'image/jpeg');
}

// Check every 3 seconds
setInterval(captureAndRecognize, 3000);
setupCamera();
