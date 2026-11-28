const { default: makeWASocket, useMultiFileAuthState } = require('@whiskeysockets/baileys');
const qrcode = require('qrcode-terminal');
const axios = require('axios');
const express = require('express');

const app = express();
app.use(express.json());

async function connectToWhatsApp() {
    const { state, saveCreds } = await useMultiFileAuthState('auth_info_baileys');
    const sock = makeWASocket({ auth: state, printQRInTerminal: false });

    // Save login credentials so you don't have to scan the QR code every time
    sock.ev.on('creds.update', saveCreds);

    sock.ev.on('connection.update', (update) => {
        const { connection, qr } = update;
        if (qr) qrcode.generate(qr, { small: true });
        if (connection === 'open') console.log('WhatsApp Bridge is ready!');
    });

    // API Doorway for Python to send outgoing messages
    app.post('/send-whatsapp', async (req, res) => {
        // Python passes the raw number (e.g., 919876543210) mapped from your contacts.json
        const { number, text } = req.body; 
        
        try {
            if (number && text) {
                // Baileys requires the format: number@s.whatsapp.net
                const jid = `${number}@s.whatsapp.net`;
                await sock.sendMessage(jid, { text: text });
                res.send({ success: true, message: "Message sent." });
            } else {
                res.status(400).send({ error: "Missing number or text in payload." });
            }
        } catch (error) {
            res.status(500).send({ error: error.message });
        }
    });

    // Start the local web server on port 3000
    app.listen(3000, () => console.log('🔌 Local API listening on port 3000'));

    sock.ev.on('messages.upsert', async (m) => {
        console.log(`\n[DEBUG] Event received! Type: ${m.type}`);
        if (m.type !== 'notify') {
            console.log("[DEBUG] Ignored: Not a real-time notify event.");
            return;
        }

        const msg = m.messages[0];
        console.log(`[DEBUG] Sender: ${msg.key.remoteJid} | fromMe: ${msg.key.fromMe}`);

        if (!msg.message) {
            console.log("[DEBUG] Ignored: No message content found.");
            return;
        }
        if (msg.key.fromMe) {
            console.log("[DEBUG] Ignored: Message was sent by me.");
            return;
        }
        if (msg.key.remoteJid.includes('@g.us') || msg.key.remoteJid === 'status@broadcast') {
            console.log("[DEBUG] Ignored: Group chat or status update.");
            return;
        }

        const content = msg.message;
        const incomingText = content.conversation ||
                             content.extendedTextMessage?.text ||
                             content.ephemeralMessage?.message?.extendedTextMessage?.text ||
                             content.ephemeralMessage?.message?.conversation;

        console.log(`[DEBUG] Extracted Text: ${incomingText}`);

        if (!incomingText) {
            console.log("[DEBUG] Ignored: Could not find text. Here is the raw WhatsApp data:");
            console.log(JSON.stringify(content, null, 2));
            return;
        }

        console.log(`\n---> SUCCESS! Sending to Qwen: "${incomingText}"\n`);

        try {
            const response = await axios.post('http://127.0.0.1:11434/api/generate', {
                model: 'qwen2.5:3b',
                prompt: `You are Misba, the personal AI assistant for Misbahuddin. Misbahuddin created and developed you. Do not say you are Qwen, an AI language model, or created by Alibaba. If anyone asks who made you or who your creator is, you must answer that Misbahuddin created you. Write a short, friendly WhatsApp reply to this message. Do not use any brackets or placeholders. Message: ${incomingText}`,
                stream: false
            });

            const aiReply = response.data.response;

            if (aiReply) {
                await sock.sendMessage(msg.key.remoteJid, { text: aiReply.trim() });
                console.log(`---> Replied: ${aiReply.trim()}`);
            }
        } catch (error) {
            console.error("[DEBUG] Ollama Error:", error.message);
        }
    });
}

connectToWhatsApp();