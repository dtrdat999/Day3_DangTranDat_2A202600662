document.addEventListener('DOMContentLoaded', () => {
    const chatForm = document.getElementById('chat-form');
    const userInput = document.getElementById('user-input');
    const chatBox = document.getElementById('chat-box');
    const sendBtn = document.getElementById('send-btn');
    const modeToggle = document.getElementById('mode-toggle');
    const modeDesc = document.getElementById('mode-desc');
    const modeTitle = document.getElementById('current-mode-title');

    // Toggle Mode Logic
    modeToggle.addEventListener('change', (e) => {
        if (e.target.checked) {
            modeDesc.textContent = "Using full Agent with API tools";
            modeTitle.innerHTML = 'AI Travel Agent <i class="fa-solid fa-bolt" style="color: #10b981; font-size: 14px; margin-left: 8px;"></i>';
        } else {
            modeDesc.textContent = "Standard LLM, no tools";
            modeTitle.innerHTML = 'AI Chatbot <i class="fa-solid fa-comment" style="color: #3b82f6; font-size: 14px; margin-left: 8px;"></i>';
        }
    });

    // Formatting basic markdown for simple bolding and lists
    function formatMarkdown(text) {
        let html = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        html = html.replace(/\n/g, '<br>');
        return `<div class="markdown-content">${html}</div>`;
    }

    // Add Message to Chat
    function appendMessage(role, content, mode = null, tokens = null) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${role}`;
        
        let avatarIcon = role === 'user' ? 'fa-user' : 'fa-robot';
        
        if (role === 'system' && mode === 'agent') {
            msgDiv.classList.add('agent-mode');
        }

        let bubbleContent = formatMarkdown(content);
        if (tokens) {
            bubbleContent += `<div class="token-badge"><i class="fa-solid fa-coins"></i> ${tokens} tokens used</div>`;
        }

        msgDiv.innerHTML = `
            <div class="avatar"><i class="fa-solid ${avatarIcon}"></i></div>
            <div class="bubble">${bubbleContent}</div>
        `;
        
        chatBox.appendChild(msgDiv);
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    // Show Typing Indicator
    function showTyping() {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message system typing-msg`;
        msgDiv.id = 'typing-indicator';
        msgDiv.innerHTML = `
            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="bubble">
                <div class="typing-indicator">
                    <span></span><span></span><span></span>
                </div>
            </div>
        `;
        chatBox.appendChild(msgDiv);
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    // Remove Typing Indicator
    function removeTyping() {
        const el = document.getElementById('typing-indicator');
        if (el) el.remove();
    }

    // Handle Form Submit (SSE Streaming)
    chatForm.addEventListener('submit', (e) => {
        e.preventDefault();
        
        const query = userInput.value.trim();
        if (!query) return;

        const currentMode = modeToggle.checked ? 'agent' : 'chatbot';

        appendMessage('user', query);
        userInput.value = '';
        sendBtn.disabled = true;
        
        showTyping();

        // Use EventSource for Server-Sent Events
        const streamUrl = `/api/stream_chat?query=${encodeURIComponent(query)}&mode=${currentMode}`;
        const eventSource = new EventSource(streamUrl);

        eventSource.onmessage = (event) => {
            const data = JSON.parse(event.data);
            
            if (data.type === 'thought') {
                removeTyping();
                appendThoughtMessage('fa-brain', 'Thinking Process', data.content, 'thought-content');
                showTyping();
            } 
            else if (data.type === 'action') {
                removeTyping();
                const actionText = `Tool: ${data.tool}\nArgs: ${JSON.stringify(data.args)}`;
                appendThoughtMessage('fa-wrench', 'Executing Action', actionText, 'action-content');
                showTyping();
            }
            else if (data.type === 'observation') {
                removeTyping();
                appendThoughtMessage('fa-eye', 'Observation', data.content, 'observation-content');
                showTyping();
            }
            else if (data.type === 'final_answer') {
                removeTyping();
                appendMessage('system', data.content, currentMode);
                eventSource.close();
                sendBtn.disabled = false;
                userInput.focus();
            }
            else if (data.type === 'error') {
                removeTyping();
                appendMessage('system', `Error: ${data.content}`);
                eventSource.close();
                sendBtn.disabled = false;
                userInput.focus();
            }
        };

        eventSource.onerror = (error) => {
            removeTyping();
            appendMessage('system', 'Connection Error: Stream interrupted.');
            eventSource.close();
            sendBtn.disabled = false;
            userInput.focus();
        };
    });

    function appendThoughtMessage(iconClass, title, content, contentClass) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message system thought-mode`;
        
        let formattedContent = content;
        if (contentClass !== 'action-content') {
            formattedContent = formatMarkdown(content);
        } else {
            formattedContent = `<div class="${contentClass}">${content}</div>`;
        }

        msgDiv.innerHTML = `
            <div class="avatar"><i class="fa-solid fa-microchip"></i></div>
            <div class="bubble">
                <div class="thought-header">
                    <i class="fa-solid ${iconClass}"></i> ${title}
                </div>
                <div class="${contentClass !== 'action-content' ? contentClass : ''}">${formattedContent}</div>
            </div>
        `;
        
        chatBox.appendChild(msgDiv);
        chatBox.scrollTop = chatBox.scrollHeight;
    }
});
