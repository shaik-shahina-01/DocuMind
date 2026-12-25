
const API_URL = "";

// ========================================
// 1. GET HTML ELEMENTS
// ========================================

const fileInput = document.getElementById("fileInput");
const uploadStatus = document.getElementById("uploadStatus");
const documentList = document.getElementById("documentList");
const documentSelect = document.getElementById("documentSelect");

const chatForm = document.getElementById("chatForm");
const questionInput = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");

const chatArea = document.getElementById("chatArea");
const welcomeMessage = document.getElementById("welcomeMessage");
const connectionStatus = document.getElementById("connectionStatus");

let currentConversationId = null;
let conversations = [];


// ========================================
// 2. COMMON HELPERS
// ========================================

function createElement(tag, className, text) {
    const element = document.createElement(tag);

    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;

    return element;
}

async function readResponse(response) {
    let data = {};

    try {
        data = await response.json();
    } catch {
        data = {};
    }

    if (!response.ok) {
        throw new Error(data.detail || `Request failed (${response.status}).`);
    }

    return data;
}


// ========================================
// 3. CHECK BACKEND
// ========================================

async function checkBackend() {
    try {
        const data = await readResponse(
            await fetch(`${API_URL}/health`)
        );

        connectionStatus.textContent =
            `Backend connected | Database records: ${data.database_records}`;

        connectionStatus.classList.remove("status-error");

    } catch (error) {
        connectionStatus.textContent =
            "Backend disconnected. Start FastAPI first.";

        connectionStatus.classList.add("status-error");

        console.error("Backend connection error:", error);
    }
}


// ========================================
// 4. DOCUMENT HISTORY
// ========================================

async function loadDocuments() {
    try {
        const data = await readResponse(
            await fetch(`${API_URL}/documents`)
        );

        const documents = data.documents || [];

        renderDocuments(documents);
        renderDocumentSelector(documents);

    } catch (error) {
        console.error("DOCUMENT HISTORY ERROR:", error);

        documentList.replaceChildren(
            createElement("li", "empty-document", "Could not load documents.")
        );
    }
}


// ========================================
// 5. DISPLAY PDF NAMES ONLY
// ========================================

function renderDocuments(documents) {
    documentList.replaceChildren();

    if (!documents || documents.length === 0) {
        documentList.appendChild(
            createElement("li", "empty-document", "No documents yet")
        );

        return;
    }

    documents.forEach((doc) => {
        const item = createElement("li", "document-item");

        const filename = createElement(
            "div",
            "document-name",
            doc.filename
        );

        item.appendChild(filename);
        documentList.appendChild(item);
    });
}


// ========================================
// 6. DOCUMENT-SPECIFIC SELECTION
// ========================================

function renderDocumentSelector(documents) {
    const previousSelection = documentSelect.value;

    documentSelect.replaceChildren();

    const allOption = document.createElement("option");

    allOption.value = "";
    allOption.textContent = "All Documents";

    documentSelect.appendChild(allOption);

    documents.forEach((doc) => {
        const option = document.createElement("option");

        option.value = doc.source_name;
        option.textContent = doc.filename;

        documentSelect.appendChild(option);
    });

    const selectionExists = documents.some(
        (doc) => doc.source_name === previousSelection
    );

    documentSelect.value = selectionExists ? previousSelection : "";
}


// ========================================
// 7. CONVERSATION PANEL
// ========================================

function addConversationPanel() {
    const sidebar = document.querySelector(".sidebar");

    if (!sidebar || document.getElementById("conversationPanel")) {
        return;
    }

    const panel = createElement("section", "conversation-panel");
    panel.id = "conversationPanel";

    const headingRow = createElement("div", "conversation-heading-row");

    headingRow.appendChild(
        createElement("h3", "conversation-heading", "Conversations")
    );

    const newButton = createElement(
        "button",
        "new-chat-button",
        "+ New chat"
    );

    newButton.type = "button";
    newButton.addEventListener("click", createNewConversation);

    headingRow.appendChild(newButton);

    const list = createElement("div", "conversation-list");
    list.id = "conversationList";

    panel.append(headingRow, list);

    const documentSection = documentList?.parentElement;

    if (documentSection && documentSection.parentElement === sidebar) {
        documentSection.insertAdjacentElement("afterend", panel);
    } else {
        sidebar.appendChild(panel);
    }
}


// ========================================
// 8. LOAD AND DISPLAY CONVERSATIONS
// ========================================

async function loadConversations() {
    const data = await readResponse(
        await fetch(`${API_URL}/conversations`)
    );

    conversations = data.conversations || [];

    renderConversations();
}


function renderConversations() {
    const list = document.getElementById("conversationList");

    if (!list) return;

    list.replaceChildren();

    if (conversations.length === 0) {
        list.appendChild(
            createElement("p", "empty-conversations", "No conversations yet")
        );

        return;
    }

    conversations.forEach((conversation) => {
        const item = createElement("div", "conversation-item");

        if (conversation.id === currentConversationId) {
            item.classList.add("active");
        }

        const openButton = createElement(
            "button",
            "conversation-open-button",
            conversation.title
        );

        openButton.type = "button";

        openButton.addEventListener("click", () => {
            openConversation(conversation.id);
        });

        const actions = createElement("div", "conversation-actions");

        const renameButton = createElement(
            "button",
            "conversation-action",
            "Rename"
        );

        renameButton.type = "button";

        renameButton.addEventListener("click", () => {
            renameConversationById(conversation);
        });

        const deleteButton = createElement(
            "button",
            "conversation-action",
            "Delete"
        );

        deleteButton.type = "button";

        deleteButton.addEventListener("click", () => {
            removeConversationById(conversation);
        });

        actions.append(renameButton, deleteButton);

        item.append(openButton, actions);

        list.appendChild(item);
    });
}


// ========================================
// 9. CREATE NEW CONVERSATION
// ========================================

async function createNewConversation() {
    try {
        const data = await readResponse(
            await fetch(`${API_URL}/conversations`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    title: "New conversation"
                })
            })
        );

        if (!data.conversation || !data.conversation.id) {
            throw new Error("Invalid conversation response from backend.");
        }

        currentConversationId = data.conversation.id;

        await loadConversations();

        displayMessages([]);

        questionInput.focus();

    } catch (error) {
        alert(`Could not create a conversation: ${error.message}`);

        console.error("CREATE CONVERSATION ERROR:", error);
    }
}


// ========================================
// 10. OPEN EXISTING CONVERSATION
// ========================================

async function openConversation(conversationId) {
    currentConversationId = conversationId;

    renderConversations();

    await loadChatHistory(conversationId);
}


// ========================================
// 11. RENAME CONVERSATION
// ========================================

async function renameConversationById(conversation) {
    const newTitle = prompt(
        "Rename conversation:",
        conversation.title
    );

    if (newTitle === null) return;

    if (!newTitle.trim()) {
        alert("Conversation title cannot be empty.");
        return;
    }

    try {
        await readResponse(
            await fetch(
                `${API_URL}/conversations/${encodeURIComponent(conversation.id)}`,
                {
                    method: "PATCH",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        title: newTitle.trim()
                    })
                }
            )
        );

        await loadConversations();

    } catch (error) {
        alert(`Could not rename conversation: ${error.message}`);
    }
}


// ========================================
// 12. DELETE CONVERSATION
// ========================================

async function removeConversationById(conversation) {
    const confirmed = confirm(
        `Delete "${conversation.title}" and its messages? Uploaded PDFs will not be deleted.`
    );

    if (!confirmed) return;

    try {
        await readResponse(
            await fetch(
                `${API_URL}/conversations/${encodeURIComponent(conversation.id)}`,
                {
                    method: "DELETE"
                }
            )
        );

        const wasCurrent = currentConversationId === conversation.id;

        if (wasCurrent) {
            currentConversationId = null;
            displayMessages([]);
        }

        await loadConversations();

        if (wasCurrent) {
            if (conversations.length > 0) {
                await openConversation(conversations[0].id);
            } else {
                await createNewConversation();
            }
        }

    } catch (error) {
        alert(`Could not delete conversation: ${error.message}`);
    }
}


// ========================================
// 13. LOAD CHAT HISTORY
// ========================================

async function loadChatHistory(conversationId) {
    try {
        const data = await readResponse(
            await fetch(
                `${API_URL}/chat-history?conversation_id=${encodeURIComponent(conversationId)}`
            )
        );

        displayMessages(data.messages || []);

        console.log("CHAT HISTORY LOADED:", data.total_messages);

    } catch (error) {
        console.error("CHAT HISTORY ERROR:", error);

        alert(`Could not load conversation: ${error.message}`);
    }
}


// ========================================
// 14. DISPLAY CHAT MESSAGES
// ========================================

function displayMessages(messages) {
    chatArea.querySelectorAll(".message").forEach((message) => {
        message.remove();
    });

    if (!messages.length) {
        if (welcomeMessage) {
            welcomeMessage.style.display = "";
        }

        return;
    }

    if (welcomeMessage) {
        welcomeMessage.style.display = "none";
    }

    messages.forEach((message) => {
        addMessage(message.role, message.content);
    });

    chatArea.scrollTop = chatArea.scrollHeight;
}


// ========================================
// 15. SPLIT ANSWER AND SOURCES
// ========================================

function splitAnswerAndSources(content) {
    const match = content.match(/\n\s*SOURCES USED:\s*\n/i);

    if (!match) {
        return {
            answer: content,
            sources: ""
        };
    }

    const index = match.index;

    return {
        answer: content.slice(0, index).trimEnd(),
        sources: content.slice(index + match[0].length).trim()
    };
}


// ========================================
// 16. ADD CHAT MESSAGE
// ========================================

function addMessage(sender, content) {
    if (welcomeMessage) {
        welcomeMessage.style.display = "none";
    }

    const message = createElement("div", "message");

    message.classList.add(
        sender === "You" ? "user-message" : "ai-message"
    );

    message.appendChild(
        createElement("div", "message-label", sender)
    );

    const parts = sender === "AI"
        ? splitAnswerAndSources(content)
        : { answer: content, sources: "" };

    const body = createElement(
        "div",
        "message-content",
        parts.answer
    );

    message.appendChild(body);

    if (parts.sources) {
        const details = document.createElement("details");

        details.className = "source-details";

        details.appendChild(
            createElement("summary", "source-summary", "Sources used")
        );

        details.appendChild(
            createElement("pre", "source-list", parts.sources)
        );

        message.appendChild(details);
    }

    chatArea.appendChild(message);

    chatArea.scrollTop = chatArea.scrollHeight;

    return message;
}


// ========================================
// 17. UPLOAD PDF
// ========================================

fileInput.addEventListener("change", async function (event) {
    event.preventDefault();

    const file = fileInput.files[0];

    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".pdf")) {
        uploadStatus.textContent = "Please select a PDF file.";
        fileInput.value = "";
        return;
    }

    const formData = new FormData();

    formData.append("file", file);

    uploadStatus.textContent = `Uploading ${file.name}...`;

    fileInput.disabled = true;

    sessionStorage.setItem(
        "documind_upload_state",
        `Upload started: ${file.name}`
    );

    try {
        const response = await fetch(`${API_URL}/upload`, {
            method: "POST",
            body: formData
        });

        const data = await readResponse(response);

        uploadStatus.textContent =
            `Uploaded successfully! ${data.chunks_stored} chunks stored.`;

        sessionStorage.setItem(
            "documind_upload_state",
            `Upload completed: ${data.filename}`
        );

        await loadDocuments();

        await checkBackend();

        addMessage(
            "AI",
            `Document processed successfully!\nPages: ${data.pages_processed}\nChunks created: ${data.chunks_created}\nChunks stored: ${data.chunks_stored}`
        );

    } catch (error) {
        uploadStatus.textContent = `Upload failed: ${error.message}`;

        sessionStorage.setItem(
            "documind_upload_state",
            `Upload failed: ${error.message}`
        );

        console.error("UPLOAD ERROR:", error);

    } finally {
        fileInput.disabled = false;
        fileInput.value = "";
    }
});


// ========================================
// 18. ASK QUESTIONS
// ========================================

chatForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const question = questionInput.value.trim();

    if (!question || sendButton.disabled) return;

    if (!currentConversationId) {
        await createNewConversation();

        if (!currentConversationId) return;
    }

    const conversationId = currentConversationId;

    const selectedSource = documentSelect.value || null;

    addMessage("You", question);

    questionInput.value = "";

    sendButton.disabled = true;

    const loadingMessage = addMessage("AI", "Thinking...");

    const loadingContent = loadingMessage.querySelector(".message-content");

    try {
        const response = await fetch(`${API_URL}/ask`, {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                question: question,
                source_name: selectedSource,
                conversation_id: conversationId
            })
        });

        const data = await readResponse(response);

        loadingMessage.remove();

        addMessage("AI", data.answer);

        await loadConversations();

    } catch (error) {
        loadingContent.textContent = `Error: ${error.message}`;

        console.error("QUESTION ERROR:", error);

    } finally {
        sendButton.disabled = false;

        questionInput.focus();

        chatArea.scrollTop = chatArea.scrollHeight;
    }
});


// ========================================
// 19. PREVENT UNINTENDED FORM RESET
// ========================================

chatForm.addEventListener("reset", function (event) {
    event.preventDefault();
});


// ========================================
// 20. INITIALIZE DOCUMIND
// ========================================

async function initializeDocuMind() {
    console.log("DOCUMIND DAY 7 SCRIPT LOADED");

    addConversationPanel();

    const previousState = sessionStorage.getItem(
        "documind_upload_state"
    );

    if (previousState) {
        uploadStatus.textContent = previousState;
    }

    await checkBackend();

    await loadDocuments();

    try {
        await loadConversations();

        if (conversations.length > 0) {
            await openConversation(conversations[0].id);
        } else {
            await createNewConversation();
        }

    } catch (error) {
        console.error("CONVERSATION INITIALIZATION ERROR:", error);

        uploadStatus.textContent =
            `Conversation setup failed: ${error.message}`;
    }
}


window.addEventListener("beforeunload", function () {
    console.warn("DOCUMIND PAGE IS RELOADING");
});

initializeDocuMind();
