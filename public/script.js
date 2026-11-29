
const isMobile =
    navigator.userAgentData?.mobile ??
    (
        /Android|iPhone|iPad|iPod|Mobile|Tablet/i.test(navigator.userAgent) ||
        (
            navigator.maxTouchPoints > 1 &&
            /Macintosh/.test(navigator.userAgent)
        )
    );

const terminalContainer = document.getElementById("terminal-container");
const mobileMessage = document.getElementById("mobile-message");

if (isMobile) {
    terminalContainer.style.display = "none";
    mobileMessage.style.display = "flex";
}

else {
    // Terminal setup

    const terminal = new Terminal({
        cursorBlink: true,
        cursorStyle: "block",
        fontFamily: "monospace",
        fontSize: 14,
        allowTransparency: false,

        theme: {
            background: "#1e1e2e",
            foreground: "#cdd6f4",
            cursor: "#f5e0dc",
            cursorAccent: "#1e1e2e",
            selectionBackground: "#585b70",
            black: "#45475a",
        }
    });

    const fitAddon = new FitAddon.FitAddon();

    terminal.loadAddon(fitAddon);
    terminal.open(document.getElementById("terminal"));

    terminal.element.style.backgroundColor = "#1e1e2e";

    fitAddon.fit();
    terminal.focus();

    // Save panel elements

    const savePanel = document.getElementById("save-panel");
    const saveHeader = document.getElementById("save-panel-header");

    const saveStatus = document.getElementById("save-status");
    const saveCodeDisplay = document.getElementById("save-code");

    const generateSaveButton = document.getElementById("generate-save");
    const copySaveButton = document.getElementById("copy-save");

    const loadSaveInput = document.getElementById("load-save-input");
    const loadSaveButton = document.getElementById("load-save");

    let currentSaveCode = "";

    // Save status

    function setSaveStatus(message, success = true) {
        saveStatus.textContent = message;
        saveStatus.style.color = success ? "#a6e3a1" : "#f38ba8";
    }

    // Save panel collapse

    saveHeader.addEventListener("click", () => {
        savePanel.classList.toggle("collapsed");
    });

    // WebSocket

    let socket;
    let reconnectAttempts = 0;
    const maxReconnectAttempts = 5;
    let reconnectTimer = null;
    let manuallyClosed = false;

    function sendCommand(data) {
        if (!socket || socket.readyState !== WebSocket.OPEN) {
            setSaveStatus("Not connected to server.", false);
            return false;
        }

        socket.send(JSON.stringify(data));
        return true;
    }

    // Generate save

    generateSaveButton.addEventListener("click", () => {
        setSaveStatus("Generating save...");

        sendCommand({
            type: "generate_save"
        });
    });

    // Copy save

    copySaveButton.addEventListener("click", async () => {
        if (!currentSaveCode) {
            setSaveStatus("Generate a save code first.", false);
            return;
        }

        try {
            await navigator.clipboard.writeText(currentSaveCode);

            setSaveStatus("Save code copied!");

            copySaveButton.textContent = "Copied!";

            setTimeout(() => {
                copySaveButton.textContent = "Copy save code";
            }, 1500);

        } catch (error) {
            setSaveStatus("Unable to access clipboard.", false);
        }
    });

    // Load save

    loadSaveButton.addEventListener("click", () => {
        const code = loadSaveInput.value.trim();

        if (!code) {
            setSaveStatus("Enter a save code first.", false);
            return;
        }

        setSaveStatus("Loading save...");

        sendCommand({
            type: "load_save",
            code: code
        });
    });

    // WebSocket connection

    function connect() {
        if (manuallyClosed) return;

        setSaveStatus("Connecting to server...");

        const protocol =
            window.location.protocol === "https:" ? "wss:" : "ws:";

        socket = new WebSocket(
            `${protocol}//${window.location.host}/ws`
        );

        socket.binaryType = "arraybuffer";

        socket.onopen = () => {
            reconnectAttempts = 0;

            terminal.write("\r\nConnected.\r\n");

            setSaveStatus("Connected.");

            resizeTerminal();
            terminal.focus();
        };

        socket.onmessage = (event) => {

            // Terminal output

            if (event.data instanceof ArrayBuffer) {
                terminal.write(new Uint8Array(event.data));
                return;
            }

            // Save responses

            try {
                const data = JSON.parse(event.data);

                if (data.type === "save_generated") {
                    currentSaveCode = data.code;
                    saveCodeDisplay.textContent = currentSaveCode;

                    setSaveStatus("Save generated successfully!");
                }

                else if (data.type === "save_loaded") {
                    setSaveStatus(
                        data.message,
                        data.success
                    );

                    if (data.success) {
                        loadSaveInput.value = "";
                    }
                }

                else if (data.type === "error") {
                    setSaveStatus(data.message, false);
                }

            } catch (error) {
                console.error("Invalid server response:", error);
            }
        };

        socket.onerror = () => {
            setSaveStatus("Connection error.", false);
        };

        socket.onclose = (event) => {
            if (manuallyClosed) return;

            if (event.code === 1000) {
                setSaveStatus("Game session ended.", false);
                return;
            }

            if (reconnectAttempts < maxReconnectAttempts) {
                reconnectAttempts++;

                const delay = Math.min(
                    1000 * Math.pow(2, reconnectAttempts - 1),
                    10000
                );

                setSaveStatus(
                    `Connection lost. Reconnecting (${reconnectAttempts}/${maxReconnectAttempts})...`,
                    false
                );

                reconnectTimer = setTimeout(connect, delay);
            }

            else {
                setSaveStatus("Unable to reconnect. Please refresh.", false);
            }
        };
    }

    // Terminal resize

    function resizeTerminal() {
        fitAddon.fit();

        if (socket && socket.readyState === WebSocket.OPEN) {
            socket.send(JSON.stringify({
                type: "resize",
                cols: terminal.cols,
                rows: terminal.rows
            }));
        }
    }

    // Terminal input

    terminal.onData((data) => {
        if (socket && socket.readyState === WebSocket.OPEN) {
            socket.send(new TextEncoder().encode(data));
        }
    });

    // Focus handling

    document.addEventListener("click", (event) => {
        if (!savePanel.contains(event.target)) {
            terminal.focus();
        }
    });

    // Browser resizing

    window.addEventListener("resize", resizeTerminal);

    // Initial connection

    connect();

    // Cleanup

    window.addEventListener("beforeunload", () => {
        manuallyClosed = true;

        if (reconnectTimer) {
            clearTimeout(reconnectTimer);
        }

        if (socket) {
            socket.close();
        }
    });
}
