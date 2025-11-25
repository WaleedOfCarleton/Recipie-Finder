const wasInternalReload = localStorage.getItem("internal_reload") === "1";
localStorage.removeItem("internal_reload");

// Elements
const chatBox = document.getElementById("chat-box");
const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const chatForm = document.getElementById("chat-form");

// Prevent form reload
chatForm.addEventListener("submit", (e) => e.preventDefault());

/* ============================================================
    PERSISTENT CHAT SNAPSHOT
============================================================ */
const DEBUG_SNAPSHOT_KEY = 'chat_snapshot_v1';
function persistChatSnapshot(reason) {
    try {
        const snapshot = {
            ts: new Date().toISOString(),
            reason: reason || null,
            step,
            userData,
            chatHTML: chatBox ? chatBox.innerHTML : ''
        };
        localStorage.setItem(DEBUG_SNAPSHOT_KEY, JSON.stringify(snapshot));
        console.info('[DEBUG] chat snapshot saved', reason || 'auto');
    } catch (e) {
        console.warn('[DEBUG] failed to save chat snapshot', e);
    }
}

function restoreChatSnapshot() {
    if (!wasInternalReload) return false;

    try {
        const raw = localStorage.getItem(DEBUG_SNAPSHOT_KEY);
        if (!raw) return false;
        const snap = JSON.parse(raw);
        if (snap && chatBox) {
            chatBox.innerHTML = snap.chatHTML || '';
            step = snap.step ?? 0;
            userData = snap.userData ?? userData;
            chatBox.scrollTop = chatBox.scrollHeight;
            console.info("Restored snapshot due to internal reload");
            return true;
        }
    } catch (e) {}
    return false;
}

// Restore immediately if available
restoreChatSnapshot();

// Conversation state
let step = 0;
let userData = {
    user_id: "1",
    ingredients: [],
    mood: "",
    temp_c: null,
    disliked: [],
    diet: null
};

// Add message to chat
function addMessage(text, sender = "bot") {
    const msg = document.createElement("div");
    msg.className = `msg ${sender}`;
    msg.innerText = text;
    chatBox.appendChild(msg);
    chatBox.scrollTop = chatBox.scrollHeight;
}

// Loader
function showLoader() {
    const loader = document.createElement("div");
    loader.className = "loader";
    loader.id = "loadingIndicator";
    chatBox.appendChild(loader);
}
function hideLoader() {
    const loader = document.getElementById("loadingIndicator");
    if (loader) loader.remove();
}

// Weather fetch
async function getTemperatureByLocation() {
    return new Promise((resolve) => {
        if (!navigator.geolocation) {
            resolve(null);
            return;
        }

        navigator.geolocation.getCurrentPosition(
            async (position) => {
                const { latitude, longitude } = position.coords;

                try {
                    const response = await fetch(
                        `https://api.open-meteo.com/v1/forecast?latitude=${latitude}&longitude=${longitude}&current_weather=true`
                    );
                    const data = await response.json();

                    resolve({
                        temp: data.current_weather.temperature,
                        lat: latitude,
                        lon: longitude
                    });

                } catch (err) {
                    resolve(null);
                }
            },
            () => resolve(null),
            { timeout: 8000 }
        );
    });
}

// Main bot flow
async function nextBotMessage(userMessage = null) {

    // STEP 0 — Ask ingredients
    if (step === 0) {
        addMessage("Hello! Please input available Ingredients");
    }

    // STEP 1 — Show mood buttons
    else if (step === 1) {
        addMessage("How are You feeling today");
        document.getElementById("mood-buttons").classList.remove("hidden");
        return;
    }

    // STEP 2 — Weather auto-detection
    else if (step === 2) {
        addMessage("Getting Current Location.....");
        showLoader();

        const result = await getTemperatureByLocation();
        hideLoader();

        if (result && result.temp !== undefined) {
            userData.temp_c = result.temp;
            addMessage("✓ Location Found!");
            addMessage(`Current temperature: ${userData.temp_c}°C`);

            addMessage("Any ingredients you do not like? (or type 'no')");
        } else {
            addMessage("✗ Error Could not detect your location. Type temperature manually:");
            step = 2.5;
            return;
        }
    }

    // STEP 2.5 — Manual temperature entry
    else if (step === 2.5) {
        userData.temp_c = parseFloat(userMessage);
        addMessage("Any ingredients you do not like? (or type 'no')");
        step = 3;
        return;
    }

    // STEP 3 — Ask diet
    else if (step === 3) {
        addMessage("Dietary Restrictions (vegan / vegetarian / keto / none)");
    }

    // STEP 4 — CALL RECOMMEND API
    else if (step === 4) {
        addMessage("Great! Getting recommendations...");
        showLoader();

        try {
            const response = await fetch("http://127.0.0.1:8000/api/recommend", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    ingredients: userData.ingredients,
                    mood: userData.mood,
                    temp_c: userData.temp_c,
                    disliked_ingredients: userData.disliked,
                    diet_type: userData.diet,
                    user_id: userData.user_id,
                    top_k: 5
                })
            });

            hideLoader();

            const raw = await response.text();
            console.log("RAW RESPONSE:", raw);

            let data;
            try {
                data = JSON.parse(raw);
            } catch (err) {
                addMessage("Error reading server response. Check backend.", "bot");
                console.error("JSON parse failed:", err);
                return;
            }

            if (!data.results || data.results.length === 0) {
                addMessage("No recipes found. Input different ingredients.");
                return;
            }

            // Render Recipes + Save Button
            addMessage("Best Recipes found for You:");

            const grid = document.createElement("div");
            grid.className = "recipe-grid";

            data.results.forEach(r => {
                const card = document.createElement("div");
                card.className = "recipe-card";

                card.innerHTML = `
                    <div><strong>${r.name}</strong></div>
                    <div>Calories: ${r.calories}</div>
                    <div>Score: ${r.final_score?.toFixed(3)}</div>

                    <button 
                        class="show-ingredients-btn"
                        data-ingredients='${JSON.stringify(r.ingredients_list || [])}'>
                        Show Ingredients
                    </button>
                

                    
                    <button type="button" class="save-btn" 
                        data-id="${r.id}"
                        data-name="${r.name}"
                        data-mood="${userData.mood}"
                        data-temp="${userData.temp_c}"
                        data-ingredients='${JSON.stringify(userData.ingredients)}'
                        data-disliked='${JSON.stringify(userData.disliked)}'
                        data-diet="${userData.diet || ''}">
                        Save to History
                    </button>
                `;

                grid.appendChild(card);
            });

            chatBox.appendChild(grid);
            chatBox.scrollTop = chatBox.scrollHeight;

            localStorage.setItem("internal_reload", "1");
            persistChatSnapshot("after-recommendations");

        } catch (err) {
            hideLoader();
            addMessage("Network error. Check if Server offline?", "bot");
            console.error("API ERROR:", err);
        }

        step = 999;
    }
}

// User input handler
sendBtn.onclick = () => {
    const msg = userInput.value.trim();
    if (!msg) return;

    addMessage(msg, "user");

    // FIXED: Handle each step properly
    if (step === 0) {
        userData.ingredients = msg.split(",").map(x => x.trim());
    } 
    else if (step === 2) {
        // Handle disliked ingredients
        if (msg.toLowerCase() === "no") {
            userData.disliked = [];
        } else {
            userData.disliked = msg.split(",").map(x => x.trim());
        }
    }
    else if (step === 2.5) {
        userData.temp_c = parseFloat(msg);
    }
    else if (step === 3) {
        // Handle diet type - normalize the input
        const dietInput = msg.toLowerCase().trim();
        if (dietInput === "none" || dietInput === "no") {
            userData.diet = null;
        } else if (["vegan", "vegetarian", "keto"].includes(dietInput)) {
            userData.diet = dietInput;
        } else {
            // Invalid diet type - ask again
            addMessage("Please enter a valid diet type: vegan, vegetarian, keto, or none", "bot");
            userInput.value = "";
            return;
        }
    }

    userInput.value = "";
    step++;
    nextBotMessage(msg);
};

// ENTER KEY SEND
userInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
        event.preventDefault();
        sendBtn.click();
    }
});

// Mood buttons
document.querySelectorAll(".mood-btn").forEach(btn => {
    btn.onclick = () => {
        const mood = btn.dataset.mood;
        userData.mood = mood;

        addMessage(`You selected: ${mood}`, "user");

        document.getElementById("mood-buttons").classList.add("hidden");
        step++;
        nextBotMessage();
    };
});

// Save history
document.addEventListener("click", async (e) => {
    if (e.target.classList.contains("save-btn")) {

        const entry = {
            user_id: "1",
            recipe_id: e.target.dataset.id,
            recipe_name: e.target.dataset.name,
            mood: e.target.dataset.mood,
            temp_c: parseFloat(e.target.dataset.temp),
            ingredients: JSON.parse(e.target.dataset.ingredients),
            disliked: JSON.parse(e.target.dataset.disliked),
            diet: e.target.dataset.diet || null
        };

        await saveUserHistory(entry);

        e.target.innerText = "Saved!";
        e.target.disabled = true;
    }
});
// Show Ingredients
document.addEventListener("click", (e) => {
    const btn = e.target.closest(".show-ingredients-btn");
    if (!btn) return;

    let ingredients;
    try {
        ingredients = JSON.parse(btn.dataset.ingredients);
    } catch {
        ingredients = [];
    }

    if (!Array.isArray(ingredients) || ingredients.length === 0) {
        addMessage("No ingredients found for this recipe.", "bot");
        return;
    }

    addMessage("Ingredients:\n- " + ingredients.join("\n- "), "bot");
});


// Save user history helper function (if not defined elsewhere)
async function saveUserHistory(entry) {
    try {
        const response = await fetch("http://127.0.0.1:8000/api/history/add", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(entry)
        });
        
        if (!response.ok) {
            console.error("Failed to save history");
            return false;
        }
        
        console.log("History saved successfully");
        return true;
    } catch (err) {
        console.error("Error saving history:", err);
        return false;
    }
}

// Start chat
nextBotMessage();