/* ============================================================
   SAVE HISTORY
============================================================ */
async function saveUserHistory(entry) {
    try {
        const response = await fetch("http://127.0.0.1:8000/api/history/add", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(entry)
        });

        return await response.json();
    } catch (err) {
        console.error("Failed to save history:", err);
    }
}

/* ============================================================
   HISTORY PAGE LOGIC (ONLY RUN ON history.html)
============================================================ */
if (window.location.pathname.includes("history.html")) {

    async function getUserHistory(user_id) {
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/history/${user_id}`);
            return await res.json();
        } catch (err) {
            return [];
        }
    }

    function renderHistory() {
        const container = document.getElementById("history-list");
        if (!container) return;

        getUserHistory("1").then(history => {
            if (!history.length) {
                container.innerHTML = "<p>No history found.</p>";
                return;
            }

            container.innerHTML = "";

            history.reverse().forEach(entry => {
                const card = document.createElement("div");
                card.className = "history-card";

                card.innerHTML = `
                    <h3>🍽 ${entry.recipe_name}</h3>
                    <p><strong>Mood:</strong> ${entry.mood}</p>
                    <p><strong>Temp:</strong> ${entry.temp_c}°C</p>
                    <p><strong>Ingredients:</strong> ${entry.ingredients.join(", ")}</p>
                    <p><strong>Disliked:</strong> ${entry.disliked?.join(", ") || "None"}</p>
                    <p><strong>Diet:</strong> ${entry.diet || "None"}</p>
                    <p class="timestamp">${new Date(entry.timestamp).toLocaleString()}</p>
                `;

                container.appendChild(card);
            });
        });
    }

    document.addEventListener("DOMContentLoaded", renderHistory);
}