let currentConversationId = "-";
let allDirectoryItems = [];

document.addEventListener("DOMContentLoaded", () => {
    fetchConfig();
    fetchDirectory();
    setupEventListeners();
});

// Fetch Connection Configuration status
async function fetchConfig() {
    try {
        const response = await fetch("/api/config");
        const config = await response.json();
        
        const badge = document.getElementById("config-status");
        const text = document.getElementById("config-status-text");
        
        badge.className = "config-badge"; // Reset class list
        
        if (config.gcp_agent_builder_active) {
            badge.classList.add("gcp");
            text.innerText = "Vertex Agent Builder (GCP)";
            document.getElementById("agent-status-label").innerText = "Online (GCP)";
        } else {
            badge.classList.add("simulation");
            text.innerText = "Local Simulation (API Mock)";
            document.getElementById("agent-status-label").innerText = "Online (Simulated)";
        }
    } catch (error) {
        console.error("Error fetching config status:", error);
    }
}

// Fetch indexed matches and venues from Elasticsearch
async function fetchDirectory() {
    const grid = document.getElementById("product-grid-container");
    
    try {
        const response = await fetch("/api/directory");
        const data = await response.json();
        allDirectoryItems = data.items || [];
        
        renderDirectory(allDirectoryItems);
    } catch (error) {
        console.error("Error fetching directory items:", error);
        grid.innerHTML = `
            <div class="loading-state">
                <i class="fa-solid fa-triangle-exclamation loading-icon" style="color:var(--color-danger);"></i>
                <p>Failed to connect to backend World Cup service.</p>
            </div>`;
    }
}

// Render directory card grid list (matches & venues)
function renderDirectory(items) {
    const grid = document.getElementById("product-grid-container");
    grid.innerHTML = "";

    if (items.length === 0) {
        grid.innerHTML = `
            <div class="loading-state">
                <i class="fa-solid fa-database loading-icon"></i>
                <p>No World Cup data found in Elasticsearch.</p>
                <p style="font-size:0.8rem; margin-top:0.5rem;">Please run <strong>./setup_elastic.sh</strong> to seed the database.</p>
            </div>`;
        return;
    }

    // Category icon mapping
    const iconMap = {
        "match": "fa-trophy",
        "restaurant": "fa-utensils",
        "transit": "fa-train",
        "fan_zone": "fa-users"
    };

    items.forEach(item => {
        const card = document.createElement("div");
        card.className = "product-card";
        card.setAttribute("data-category", item.category || item.type);
        
        const categoryIcon = iconMap[item.category] || iconMap[item.type] || "fa-box";
        const tagClass = `tag-${item.category || item.type}`;
        
        let cardHTML = "";

        if (item.type === "match") {
            // Match card rendering
            cardHTML = `
                <div class="product-image-container">
                    <span class="product-category-tag ${tagClass}"><i class="fa-solid ${categoryIcon}"></i> MATCH</span>
                    <i class="fa-solid ${categoryIcon} product-image-fallback" style="opacity:0.25;"></i>
                </div>
                <div class="product-info">
                    <h4 class="product-title" title="${item.teams}">${item.teams}</h4>
                    <p class="product-desc">${item.description}</p>
                    <div class="card-meta-row" style="margin-top:auto;">
                        <span><i class="fa-solid fa-calendar-days"></i> ${item.date}</span>
                        <span><i class="fa-solid fa-clock"></i> ${item.time}</span>
                    </div>
                    <div class="product-footer">
                        <div class="product-price">
                            <i class="fa-solid fa-map-pin"></i> ${item.venue}
                        </div>
                        <button class="buy-btn" onclick="showLocationAlert('${item.venue}')"><i class="fa-solid fa-chevron-right"></i></button>
                    </div>
                </div>
            `;
        } else {
            // Venue card rendering (dining, transit, fan zones)
            const surgeClass = `surge-${item.surge_level}`;
            const transitClass = `transit-${item.transit_status}`;
            
            cardHTML = `
                <div class="product-image-container">
                    <span class="product-category-tag ${tagClass}">
                        <i class="fa-solid ${categoryIcon}"></i> ${item.category.replace('_', ' ').toUpperCase()}
                    </span>
                    <i class="fa-solid ${categoryIcon} product-image-fallback" style="opacity:0.2;"></i>
                </div>
                <div class="product-info">
                    <h4 class="product-title" title="${item.name}">${item.name}</h4>
                    <p class="product-desc">${item.description}</p>
                    
                    <div class="card-meta-row" style="margin-top:auto; flex-wrap:wrap; gap:0.4rem;">
                        <span class="badge ${surgeClass}">Surge: ${item.surge_level}</span>
                        <span class="badge ${transitClass}" style="text-transform:capitalize;">Transit: ${item.transit_status}</span>
                    </div>
                    
                    <div class="product-footer">
                        <div class="product-price">
                            <i class="fa-solid fa-location-dot"></i> Near ${item.stadium}
                        </div>
                        <button class="buy-btn" onclick="showLocationAlert('${item.name}')"><i class="fa-solid fa-map"></i></button>
                    </div>
                </div>
            `;
        }

        card.innerHTML = cardHTML;
        grid.appendChild(card);
    });
}

// Map alert display helper
function showLocationAlert(name) {
    alert(`Routing you to ${name} in Google Maps. Safe travels on match day!`);
}

// Setup Filters and Input Queries
function setupEventListeners() {
    const searchInput = document.getElementById("search-input");
    const filterBtns = document.querySelectorAll(".filter-btn");
    const chatTrigger = document.getElementById("chat-trigger");
    const chatClose = document.getElementById("chat-close");
    const chatDrawer = document.getElementById("chat-drawer");
    const chatInput = document.getElementById("chat-input");
    const chatSendBtn = document.getElementById("chat-send-btn");

    // Client-side search filtering
    searchInput.addEventListener("input", (e) => {
        const query = e.target.value.toLowerCase().trim();
        const activeCategoryBtn = document.querySelector(".filter-btn.active");
        const category = activeCategoryBtn.getAttribute("data-category");
        
        filterCatalog(query, category);
    });

    // Category button filter trigger
    filterBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            filterBtns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            
            const category = btn.getAttribute("data-category");
            const query = searchInput.value.toLowerCase().trim();
            
            filterCatalog(query, category);
        });
    });

    // Chat Drawer Toggles
    chatTrigger.addEventListener("click", () => {
        chatDrawer.classList.add("active");
        chatInput.focus();
    });

    chatClose.addEventListener("click", () => {
        chatDrawer.classList.remove("active");
    });

    // Message sending actions
    chatSendBtn.addEventListener("click", sendChatMessage);
    chatInput.addEventListener("keypress", (e) => {
        if (e.key === "Enter") sendChatMessage();
    });
}

// Filters catalog cards on display based on search box & category tag
function filterCatalog(query, category) {
    const cards = document.querySelectorAll(".product-card");
    
    cards.forEach(card => {
        const cardCategory = card.getAttribute("data-category");
        const title = card.querySelector(".product-title").innerText.toLowerCase();
        const desc = card.querySelector(".product-desc").innerText.toLowerCase();
        
        const matchesCategory = (category === "all" || cardCategory === category);
        const matchesSearch = (title.includes(query) || desc.includes(query));
        
        if (matchesCategory && matchesSearch) {
            card.style.display = "flex";
        } else {
            card.style.display = "none";
        }
    });
}

// Append Chat Message Row
function appendMessage(text, isUser = false) {
    const container = document.getElementById("chat-messages");
    const msg = document.createElement("div");
    msg.className = `message ${isUser ? 'user-msg' : 'bot-msg'}`;
    
    if (isUser) {
        msg.innerHTML = `<p>${escapeHTML(text)}</p>`;
    } else {
        // Parse basic markdown bullet points and bold text
        let formattedText = text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\n•\s*(.*?)(?=\n|$)/g, '<p>• $1</p>')
            .replace(/\n\n/g, '</p><p>');
            
        if (!formattedText.startsWith("<p>")) {
            formattedText = `<p>${formattedText.replace(/\n/g, '<br>')}</p>`;
        }
        
        msg.innerHTML = formattedText;
    }
    
    container.appendChild(msg);
    container.scrollTop = container.scrollHeight;
    return msg;
}

// Escape simple HTML input tags
function escapeHTML(text) {
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
}

// POST message to API & handle reply
async function sendChatMessage() {
    const input = document.getElementById("chat-input");
    const queryText = input.value.trim();
    if (!queryText) return;
    
    input.value = "";
    appendMessage(queryText, true);

    // Append Typing Indicator
    const typingMsg = appendMessage("...", false);
    typingMsg.style.opacity = 0.5;

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                message: queryText,
                conversation_id: currentConversationId
            })
        });

        if (!response.ok) throw new Error("API call failed.");
        const data = await response.json();
        
        // Remove typing indicator and append real message
        typingMsg.remove();
        appendMessage(data.reply, false);
        
        // Store conversation ID for subsequent context calls
        currentConversationId = data.conversation_id;

    } catch (error) {
        typingMsg.remove();
        appendMessage("Sorry, I encountered an error communicating with the agent builder service. Please check configuration variables.", false);
        console.error(error);
    }
}
