async function login() {
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    if (!email || !password) {
        alert("Inserisci email e password");
        return;
    }

    const res = await fetch("/auth/login", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({email, password})
    });

    const data = await res.json();
    alert(data.message || data.error);

    if (res.status === 200) {
        location.href = "/static/chat.html";
    }
}

async function registerUser() {
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    if (!email || !password) {
        alert("Inserisci email e password");
        return;
    }

    const res = await fetch("/auth/register", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({email, password})
    });

    const data = await res.json();
    alert(data.message || data.error);

    if (res.status === 201) {
        location.href = "/static/login.html";
    }
}

async function logout() {
    await fetch("/auth/logout", {method: "POST"});
    location.href = "/static/login.html";
}

async function loadMessages() {
    const res = await fetch("/messages");

    if (res.status !== 200) {
        location.href = "/static/login.html";
        return;
    }

    const data = await res.json();
    const box = document.getElementById("messagesBox");

    if (!data.items || data.items.length === 0) {
        box.innerHTML = '<div class="empty">Nessun messaggio ancora</div>';
        return;
    }

    box.innerHTML = data.items.map(m => {
        const date = new Date(m.timestamp);
        const timeStr = date.toLocaleString("it-IT", {
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        });

        const isOwn = m.author === document.getElementById("userEmail").textContent;

        return `
            <div class="message ${isOwn ? "own" : ""}">
                <div class="msg-header">
                    <strong>${escapeHtml(m.author)}</strong>
                    <span class="time">${timeStr}</span>
                </div>
                <div class="msg-text">${escapeHtml(m.text)}</div>
                ${isOwn ? `<button class="btn-delete" onclick="deleteMessage('${m.id}')">🗑 Elimina</button>` : ""}
            </div>
        `;
    }).join("");
}

async function sendMessage() {
    const textarea = document.getElementById("messageText");
    const text = textarea.value.trim();

    if (!text) {
        alert("Scrivi un messaggio!");
        return;
    }

    const res = await fetch("/messages", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({text})
    });

    if (res.status !== 201) {
        const data = await res.json();
        alert(data.error || "Errore");
        return;
    }

    textarea.value = "";
    document.getElementById("charCount").textContent = "0/500";
    loadMessages();
}

async function deleteMessage(id) {
    if (!confirm("Elimina questo messaggio?")) return;

    const res = await fetch(`/messages/${id}`, {method: "DELETE"});

    if (res.status !== 200) {
        const data = await res.json();
        alert(data.error || "Errore");
        return;
    }

    loadMessages();
}

document.addEventListener("DOMContentLoaded", () => {
    const textarea = document.getElementById("messageText");
    if (textarea) {
        textarea.addEventListener("input", (e) => {
            document.getElementById("charCount").textContent = `${e.target.value.length}/500`;
        });
    }
    if (location.pathname.includes("chat.html")) {
        const user = document.cookie
            .split("; ")
            .find(row => row.startsWith("user="));

        if (user) {
            const userData = JSON.parse(decodeURIComponent(user.split("=")[1]));
            document.getElementById("userEmail").textContent = userData.email;
        }

        loadMessages();
        setInterval(loadMessages, 1000);
    }
});

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}
