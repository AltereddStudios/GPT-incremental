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

    const savePanel = document.getElementById("save-panel");
    const saveHeader = document.getElementById("save-panel-header");

    saveHeader.addEventListener("click", () => {
        savePanel.classList.toggle("collapsed");
    });

    // websocket connection
    let socket;
    let reconnectAttempts = 0;
    const maxReconnectAttempts = 5;
    let reconnectTimer = null;
    let manuallyClosed = false;

    // save elements
    const saveCodeDisplay = document.getElementById("save-code");
    const generateSaveButton = document.getElementById("generate-save");
    const copySaveButton = document.getElementById("copy-save");

    const loadSaveInput = document.getElementById("load-save-input");
    const loadSaveButton = document.getElementById("load-save");

    let currentSaveCode = "";

    function sendCommand(data) {
        if (!socket || socket.readyState !== WebSocket.OPEN) {
            terminal.write("\r\nNot connected to server.\r\n");
            return false;
        }

        socket.send(JSON.stringify(data));
        return true;
    }

    // generate save
    generateSaveButton.addEventListener("click", () => {
        sendCommand({
            type: "generate_save"
        });
    });

    // copy save
    copySaveButton.addEventListener("click", async () => {
        if (!currentSaveCode) {
            terminal.write("\r\nGenerate a save code first.\r\n");
            return;
        }

        try {
            await navigator.clipboard.writeText(currentSaveCode);

            copySaveButton.textContent = "Copied!";

            setTimeout(() => {
                copySaveButton.textContent = "Copy save code";
            }, 1500);

        } catch (error) {
            terminal.write("\r\nUnable to access clipboard.\r\n");
        }
    });

    // load save
    loadSaveButton.addEventListener("click", () => {
        const code = loadSaveInput.value.trim();

        if (!code) {
            terminal.write("\r\nEnter a save code first.\r\n");
            return;
        }

        sendCommand({
            type: "load_save",
            code: code
        });
    });

    // websocket connection
    function connect() {
        if (manuallyClosed) return;

        terminal.write("\r\nConnecting to server...\r\n");

        const protocol =
            window.location.protocol === "https:" ? "wss:" : "ws:";

        socket = new WebSocket(
            `${protocol}//${window.location.host}/ws`
        );

        socket.binaryType = "arraybuffer";

        socket.onopen = () => {
            reconnectAttempts = 0;

            terminal.write("\r\nConnected.\r\n");

            resizeTerminal();
            terminal.focus();
        };

        socket.onmessage = (event) => {
            if (event.data instanceof ArrayBuffer) {
                terminal.write(new Uint8Array(event.data));
                return;
            }

            try {
                const data = JSON.parse(event.data);

                if (data.type === "save_generated") {
                    currentSaveCode = data.code;
                    saveCodeDisplay.textContent = currentSaveCode;
                }

                else if (data.type === "save_loaded") {
                    terminal.write(
                        `\r\n${data.message}\r\n`
                    );

                    if (data.success) {
                        loadSaveInput.value = "";
                    }
                }

                else if (data.type === "error") {
                    terminal.write(
                        `\r\n${data.message}\r\n`
                    );
                }

            } catch (error) {
                console.error("Invalid server response:", error);
            }
        };

        socket.onerror = () => {
            terminal.write("\r\nConnection error.\r\n");
        };

        socket.onclose = (event) => {
            if (manuallyClosed) return;

            if (event.code === 1000) {
                terminal.write("\r\nGame session ended.\r\n");
                return;
            }

            if (reconnectAttempts < maxReconnectAttempts) {
                reconnectAttempts++;

                const delay = Math.min(
                    1000 * Math.pow(2, reconnectAttempts - 1),
                    10000
                );

                terminal.write(
                    `\r\nConnection lost. Reconnecting (${reconnectAttempts}/${maxReconnectAttempts})...\r\n`
                );

                reconnectTimer = setTimeout(connect, delay);
            }

            else {
                terminal.write(
                    "\r\nUnable to reconnect. Please refresh the page.\r\n"
                );
            }
        };
    }

    // terminal resize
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

    // input
    terminal.onData((data) => {
        if (socket && socket.readyState === WebSocket.OPEN) {
            socket.send(new TextEncoder().encode(data));
        }
    });

    // focusing
    document.addEventListener("click", (event) => {
        if (!savePanel.contains(event.target)) {
            terminal.focus();
        }
    });

    // browser resizing
    window.addEventListener("resize", resizeTerminal);

    // initial connection
    connect();

    // cleanup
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