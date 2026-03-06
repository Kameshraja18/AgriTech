document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("crop-form");
    const resultContainer = document.getElementById("result-container");
    const resultText = document.getElementById("result-text");
    const guideContainer = document.getElementById("guide-container");
    const guideTitle = document.getElementById("guide-title");
    const guideTimeline = document.getElementById("guide-timeline");
    const guideHowToPlant = document.getElementById("guide-how-to-plant");
    const guideFertilizer = document.getElementById("guide-fertilizer");
    const guideIdealRainfall = document.getElementById("guide-ideal-rainfall");
    const guidePostHarvest = document.getElementById("guide-post-harvest");
    const progressBar = document.getElementById("progress-bar");
    const submitBtn = document.getElementById("submit-btn");

    // Progress bar tracking
    function updateProgress() {
        const inputs = form.querySelectorAll("input[required], select[required]");
        const filled = Array.from(inputs).filter(input => input.value.trim() !== "").length;
        const progress = (filled / inputs.length) * 100;
        if (progressBar) progressBar.style.width = progress + "%";
    }

    form.addEventListener("input", updateProgress);
    form.addEventListener("change", updateProgress);

    // Field validation
    function validateField(field) {
        const formGroup = field.closest(".form-group");
        const isValid = field.value.trim() !== "" && field.checkValidity();

        formGroup.classList.remove("error", "success");
        if (field.value.trim() !== "") {
            formGroup.classList.add(isValid ? "success" : "error");
        }
        return isValid;
    }

    form.querySelectorAll("input, select").forEach(field => {
        field.addEventListener("blur", () => validateField(field));
    });

    // Form submission
    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        // Validate all fields
        const fields = form.querySelectorAll("input[required], select[required]");
        let isAllValid = true;
        fields.forEach(field => {
            if (!validateField(field)) isAllValid = false;
        });

        if (!isAllValid) {
            const firstError = form.querySelector(".form-group.error");
            if (firstError) firstError.scrollIntoView({ behavior: "smooth", block: "center" });
            return;
        }

        // Show loading
        submitBtn.innerHTML = '<span class="loading"></span> Analyzing Your Farm...';
        submitBtn.disabled = true;
        displayLoading();

        // Get form data
        const formData = new FormData(form);
        const data = {};
        formData.forEach((value, key) => {
            const el = document.getElementsByName(key)[0];
            data[key] = el.type === "number" ? parseFloat(value) : value;
        });

        try {
            // Recommendation Prompt
            const prompt = `Act as an expert agricultural AI. Based on the following farm conditions, recommend the best crop and provide a detailed farming guide.
                - Soil pH: ${data.pH}
                - Temperature: ${data.Temperature}°C
                - Rainfall: ${data.Rainfall} mm
                - Soil Type: ${data.Soil_Type}
                - Season: ${data.Season}
                - Market Demand: ${data.Market_Demand}
                - Fertilizer Used: ${data.Fertilizer_Used}
                - Pest Issue: ${data.Pest_Issue}
                - Irrigation Method: ${data.Irrigation_Method}

                Respond ONLY in JSON format:
                {
                  "crop": "Recommended Crop Name",
                  "guide": {
                    "title": "Farming Guide for [Crop Name]",
                    "timeline": "Detailed timeline (planting, growth, harvest).",
                    "how_to_plant": "Step-by-step planting instructions.",
                    "fertilizer": "Fertilizer application plan.",
                    "ideal_rainfall": "Water/rainfall requirements.",
                    "post_harvest": "Instructions for post-harvest care."
                  }
                }`;

            // Call backend API (preferred) or Gemini directly
            // For now, using direct fetch to Gemini as in original (but with a better approach)
            const result = await callGeminiAPI(prompt);

            if (result && result.crop && result.guide) {
                displayResultAndGuide(result.crop, result.guide);
                resultContainer.scrollIntoView({ behavior: "smooth" });
            } else {
                throw new Error("Invalid response from AI");
            }
        } catch (error) {
            console.error("Error:", error);
            displayError("Could not generate plan. Please try again or check your connection.");
        } finally {
            submitBtn.innerHTML = "Get Full Farming Plan";
            submitBtn.disabled = false;
        }
    });

    async function callGeminiAPI(prompt) {
        // This should ideally go through our /api/chat or a new dedicated route
        // But for consistency with original script.js, we'll keep it here 
        // using the chat endpoint if available or just mocking for now if no key

        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: prompt })
        });

        if (!response.ok) throw new Error("API failed");

        const data = await response.json();
        const text = data.response;

        // Extract JSON from response if it's wrapped in markers
        const jsonMatch = text.match(/\{[\s\S]*\}/);
        if (jsonMatch) {
            return JSON.parse(jsonMatch[0]);
        }
        throw new Error("No JSON found in response");
    }

    function displayLoading() {
        resultContainer.classList.remove("hidden");
        resultText.textContent = "Curating your personalized crop guide...";
        guideContainer.classList.add("hidden");
    }

    function displayError(message) {
        resultContainer.classList.remove("hidden");
        resultText.textContent = message;
        guideContainer.classList.add("hidden");
    }

    function formatAIResponse(text) {
        if (!text) return "";
        let formatted = text.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
        formatted = formatted.replace(/\n/g, "<br>");
        return formatted;
    }

    function displayResultAndGuide(cropName, guide) {
        resultContainer.classList.remove("hidden");
        resultText.textContent = cropName;
        guideTitle.textContent = guide.title;
        guideTimeline.innerHTML = formatAIResponse(guide.timeline);
        guideHowToPlant.innerHTML = formatAIResponse(guide.how_to_plant);
        guideFertilizer.innerHTML = formatAIResponse(guide.fertilizer);
        guideIdealRainfall.innerHTML = formatAIResponse(guide.ideal_rainfall);
        guidePostHarvest.innerHTML = formatAIResponse(guide.post_harvest);
        guideContainer.classList.remove("hidden");
    }

    // Initialize Particles (Three.js)
    if (typeof THREE !== 'undefined') {
        initThreeJS();
    }
});

let scene, camera, renderer, particles;
function initThreeJS() {
    const canvas = document.getElementById("three-canvas");
    if (!canvas) return;

    scene = new THREE.Scene();
    camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
    camera.position.z = 50;

    renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setClearColor(0x000000, 0);

    const geometry = new THREE.BufferGeometry();
    const count = 100;
    const pos = new Float32Array(count * 3);
    const cols = new Float32Array(count * 3);
    const c1 = new THREE.Color(0x2e7d32);
    const c2 = new THREE.Color(0x4caf50);

    for (let i = 0; i < count; i++) {
        const i3 = i * 3;
        pos[i3] = (Math.random() - 0.5) * 200;
        pos[i3 + 1] = (Math.random() - 0.5) * 200;
        pos[i3 + 2] = (Math.random() - 0.5) * 100;
        const c = Math.random() > 0.5 ? c1 : c2;
        cols[i3] = c.r; cols[i3 + 1] = c.g; cols[i3 + 2] = c.b;
    }

    geometry.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    geometry.setAttribute("color", new THREE.BufferAttribute(cols, 3));

    const mat = new THREE.PointsMaterial({ size: 2, vertexColors: true, transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending });
    particles = new THREE.Points(geometry, mat);
    scene.add(particles);

    function animate() {
        requestAnimationFrame(animate);
        particles.rotation.x += 0.001;
        particles.rotation.y += 0.002;
        renderer.render(scene, camera);
    }
    animate();

    window.addEventListener("resize", () => {
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
    });
}
