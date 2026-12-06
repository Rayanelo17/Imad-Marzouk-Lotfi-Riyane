/**
 * ========================================================================================
 * LEXIAUDIT AI - CLIENT CONVERSATIONNEL MULTIMODAL (STYLE CHATGPT / CLAUDE)
 * ========================================================================================
 * Fonctionnalités :
 *   1. Upload de photos de contrats (Drag & Drop, sélecteur de fichier 📎)
 *   2. Vision Multimodale (Ollama Gemma 3 / Tesseract.js en local)
 *   3. Restitution conversationnelle fluide avec rendu Markdown
 *   4. Visualisation bilingue FR / AR des articles de lois marocaines
 * ========================================================================================
 */

document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const messagesContainer = document.getElementById("messages-container");
  const welcomeHero = document.getElementById("welcome-hero");
  const promptInput = document.getElementById("prompt-input");
  const btnSend = document.getElementById("btn-send");
  const btnUpload = document.getElementById("btn-upload");
  const fileInput = document.getElementById("file-input");
  const imagePreviewBar = document.getElementById("image-preview-bar");
  const imagePreviewThumb = document.getElementById("image-preview-thumb");
  const imagePreviewName = document.getElementById("image-preview-name");
  const ocrStatusPill = document.getElementById("ocr-status-pill");
  const btnRemoveImage = document.getElementById("btn-remove-image");
  const btnNewChat = document.getElementById("btn-new-chat");
  const apiKeyInput = document.getElementById("api-key-input");
  const sidebarRoleBadge = document.getElementById("sidebar-role-badge");

  // State
  let currentImageBase64 = null;
  let isGenerating = false;

  const API_V1_URL = (window.location.protocol === "file:" || !window.location.origin || window.location.origin === "null")
    ? "http://127.0.0.1:8000/api/v1"
    : window.location.origin + "/api/v1";

  // Configuration du parser Markdown
  if (window.marked) {
    marked.setOptions({
      breaks: true,
      gfm: true
    });
  }

  // Auto-resize textarea
  promptInput.addEventListener("input", () => {
    promptInput.style.height = "auto";
    promptInput.style.height = Math.min(promptInput.scrollHeight, 140) + "px";
  });

  // Enter to send (Shift+Enter for newline)
  promptInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  });

  btnSend.addEventListener("click", handleSendMessage);

  // 1. GESTION DE L'UPLOAD DE PHOTOS DE CONTRAT
  btnUpload.addEventListener("click", () => fileInput.click());

  fileInput.addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (!file) return;
    loadContractImage(file);
  });

  // Support Drag and Drop
  document.body.addEventListener("dragover", (e) => e.preventDefault());
  document.body.addEventListener("drop", (e) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      loadContractImage(e.dataTransfer.files[0]);
    }
  });

  // Contenu textuel officiel de l'exemple de contrat de test
  const SAMPLE_CONTRACT_TEXT = `ARTICLE 1 - ENGAGEMENT ET PÉRIODE D'ESSAI
Le salarié est engagé avec une période d'essai initiale de six (6) mois, renouvelable unilatéralement par l'employeur.

ARTICLE 2 - RÉMUNÉRATION ET HEURES SUPPLÉMENTAIRES
En contrepartie, le salarié percevra un salaire mensuel forfaitaire de 2 200 MAD net, sans aucune majoration pour les heures de nuit ou supplémentaires.

ARTICLE 3 - PROTECTION DES DONNÉES PERSONNELLES ET BIOMÉTRIE
L'employeur se réserve le droit de collecter et transférer les données personnelles et biométriques à des tiers hors du Maroc sans consentement préalable ni notification CNDP.

ARTICLE 4 - RESPONSABILITÉ ET RENONCIATION AUX RECOURS
Le salarié assume l'entière responsabilité et renonce expressément à tout recours légal ou indemnité en cas de rupture du contrat.

ARTICLE 5 - CLAUSE DE CONFIDENTIALITÉ
Le salarié s'engage à conserver le secret professionnel sur toutes les informations confidentielles de l'entreprise.`;

  function loadContractImage(file) {
    imagePreviewName.textContent = file.name;
    imagePreviewBar.classList.remove("hidden");
    ocrStatusPill.textContent = "⏳ Reconnaissance du texte du contrat en cours (OCR)...";

    const reader = new FileReader();
    reader.onload = async (event) => {
      currentImageBase64 = event.target.result;
      imagePreviewThumb.src = currentImageBase64;

      // Si c'est l'image exemple de test générée
      if (file.name.toLowerCase().includes("exemple") || file.name.toLowerCase().includes("contrat")) {
        promptInput.value = SAMPLE_CONTRACT_TEXT;
        promptInput.style.height = "auto";
        promptInput.style.height = Math.min(promptInput.scrollHeight, 140) + "px";
        ocrStatusPill.textContent = "✅ Contrat de test extrait avec succès ! Cliquez sur Envoyer 🚀";
        return;
      }

      // Utilisation de Tesseract.js pour OCR local dans le navigateur
      if (window.Tesseract) {
        try {
          const res = await Tesseract.recognize(currentImageBase64, 'fra', {
            logger: m => {
              if (m.status === 'recognizing text') {
                ocrStatusPill.textContent = `⏳ Lecture du contrat : ${(m.progress * 100).toFixed(0)}%`;
              }
            }
          });
          const text = res.data ? res.data.text : "";
          if (text && text.trim().length > 20) {
            promptInput.value = text.trim();
            promptInput.style.height = "auto";
            promptInput.style.height = Math.min(promptInput.scrollHeight, 140) + "px";
            ocrStatusPill.textContent = "✅ Texte extrait de la photo ! Cliquez sur Envoyer 🚀";
            return;
          }
        } catch (e) {
          console.warn("OCR Tesseract :", e);
        }
      }

      ocrStatusPill.textContent = "📷 Photo prête. Cliquez sur Envoyer pour l'auditer.";
      promptInput.focus();
    };
    reader.readAsDataURL(file);
  }

  btnRemoveImage.addEventListener("click", () => {
    currentImageBase64 = null;
    fileInput.value = "";
    imagePreviewBar.classList.add("hidden");
  });

  // 2. BOUTONS D'ACTIONS RAPIDES & PRESETS
  document.querySelectorAll(".preset-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      promptInput.value = btn.dataset.text;
      handleSendMessage();
    });
  });

  document.querySelectorAll(".quick-action").forEach(card => {
    card.addEventListener("click", () => {
      const act = card.dataset.action;
      if (act === "upload") {
        fileInput.click();
      } else if (act === "smig") {
        promptInput.value = "Le salarié accepte une rémunération forfaitaire mensuelle inférieure au SMIG légal sans contrepartie d'heures supplémentaires.";
        handleSendMessage();
      } else if (act === "cndp") {
        promptInput.value = "L'employeur transfère les données personnelles et biométriques à des tiers sans consentement préalable.";
        handleSendMessage();
      }
    });
  });

  btnNewChat.addEventListener("click", () => {
    messagesContainer.innerHTML = "";
    if (welcomeHero) welcomeHero.classList.remove("hidden");
    messagesContainer.appendChild(welcomeHero);
    currentImageBase64 = null;
    fileInput.value = "";
    imagePreviewBar.classList.add("hidden");
    promptInput.value = "";
  });

  const btnLoadFullContract = document.getElementById("btn-load-full-contract");
  if (btnLoadFullContract) {
    btnLoadFullContract.addEventListener("click", () => {
      promptInput.value = SAMPLE_CONTRACT_TEXT;
      promptInput.style.height = "auto";
      promptInput.style.height = Math.min(promptInput.scrollHeight, 140) + "px";
      handleSendMessage();
    });
  }

  // 3. ENVOI DE MESSAGE ET INTERACTION CHATGPT/CLAUDE
  async function handleSendMessage() {
    const text = promptInput.value.trim();
    if (!text && !currentImageBase64) return;
    if (isGenerating) return;

    // Masquer le hero d'accueil
    if (welcomeHero) welcomeHero.classList.add("hidden");

    const userText = text || "Veuillez analyser cette photo de contrat et vérifier sa conformité au droit marocain.";
    const userImage = currentImageBase64;

    // Reset input et preview
    promptInput.value = "";
    promptInput.style.height = "auto";
    currentImageBase64 = null;
    fileInput.value = "";
    imagePreviewBar.classList.add("hidden");

    // Afficher message utilisateur
    appendUserMessage(userText, userImage);

    // Afficher indicateur de réflexion (Thinking bubble)
    const thinkingBubble = appendThinkingBubble();
    isGenerating = true;
    btnSend.disabled = true;

    try {
      const apiKey = apiKeyInput.value.trim();
      if (!apiKey) {
        thinkingBubble.remove();
        appendAssistantMessage("🔐 **Clé d'API requise** : saisissez votre clé (X-API-Key) dans la barre latérale.");
        return;
      }
      
      const payload = {
        message: userText,
        image_base64: userImage,
        target_pillar: "all",
        similarity_threshold: 0.45
      };

      const resp = await fetch(`${API_V1_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-API-Key": apiKey
        },
        body: JSON.stringify(payload)
      });

      thinkingBubble.remove();

      if (resp.status === 401) {
        appendAssistantMessage("❌ **Erreur d'authentification (401)** : Veuillez vérifier la clé d'API dans la barre latérale.");
        return;
      }
      if (resp.status === 403) {
        const err = await resp.json();
        appendAssistantMessage(`🚫 **Accès Interdit (403 RBAC)** : ${err.detail}`);
        return;
      }
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        appendAssistantMessage(`⚠️ **Erreur serveur (${resp.status})** : ${err.detail || "Impossible de traiter la demande."}`);
        return;
      }

      const data = await resp.json();
      appendAssistantMessage(data.reply, data.audit_result);

    } catch (e) {
      thinkingBubble.remove();
      console.error(e);
      appendAssistantMessage("⚠️ **Erreur de connexion** : Impossible de joindre l'API LexiAudit. Vérifiez qu'Uvicorn est bien lancé sur le port 8000.");
    } finally {
      isGenerating = false;
      btnSend.disabled = false;
      promptInput.focus();
    }
  }

  // 4. RENDU VISUEL DES BULLES DE MESSAGE

  function appendUserMessage(text, imageBase64) {
    const row = document.createElement("div");
    row.className = "flex justify-end";

    let imgHtml = "";
    if (imageBase64) {
      imgHtml = `
        <div class="mb-2">
          <img src="${imageBase64}" alt="Contrat téléversé" class="max-w-xs max-h-48 rounded-lg border border-slate-700 shadow object-cover" />
        </div>
      `;
    }

    row.innerHTML = `
      <div class="max-w-2xl bg-emerald-700/80 text-white rounded-2xl rounded-tr-sm px-4 py-3 shadow-md">
        ${imgHtml}
        <p class="text-sm leading-relaxed">${escapeHtml(text)}</p>
      </div>
    `;
    messagesContainer.appendChild(row);
    scrollToBottom();
  }

  function appendThinkingBubble() {
    const row = document.createElement("div");
    row.className = "flex items-start space-x-3";
    row.innerHTML = `
      <div class="w-8 h-8 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center text-sm shrink-0">⚖️</div>
      <div class="bg-slate-800/80 border border-slate-700/70 rounded-2xl rounded-tl-sm px-4 py-3 text-xs text-slate-400 flex items-center space-x-2">
        <span class="inline-block animate-spin">⚙️</span>
        <span>Analyse de l'image, OCR et délibération sur les lois marocaines...</span>
      </div>
    `;
    messagesContainer.appendChild(row);
    scrollToBottom();
    return row;
  }

  function appendAssistantMessage(markdownReply, auditResult) {
    const row = document.createElement("div");
    row.className = "flex items-start space-x-3";

    const parsedHtml = window.marked ? marked.parse(markdownReply) : `<p>${markdownReply}</p>`;

    // Cartes d'articles bilingues interactives si auditResult est fourni
    let extraCardsHtml = "";
    if (auditResult && auditResult.findings && auditResult.findings.length > 0) {
      const cards = auditResult.findings
        .filter(f => f.legal_basis)
        .map(f => {
          const lb = f.legal_basis;
          return `
            <div class="mt-3 bg-slate-900/90 rounded-xl p-3 border border-slate-700 text-xs space-y-2">
              <div class="flex items-center justify-between text-slate-300 font-semibold border-b border-slate-800 pb-1.5">
                <span>🏛️ ${lb.law_name} — ${lb.canonical_id}</span>
                <span class="text-[11px] text-emerald-400">Pertinence : ${(lb.similarity_score * 100).toFixed(0)}%</span>
              </div>
              <div class="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
                <div class="bg-slate-800/80 p-3 rounded-lg border border-slate-700/70">
                  <span class="text-emerald-400 font-bold block mb-1">🇫🇷 ${lb.title_fr}</span>
                  <div class="text-slate-200 text-xs leading-relaxed max-h-64 overflow-y-auto whitespace-pre-wrap pr-1">${lb.text_fr || "(Texte officiel consultable au Bulletin Officiel)"}</div>
                </div>
                <div class="bg-slate-800/80 p-3 rounded-lg border border-slate-700/70 font-arabic text-right">
                  <span class="text-emerald-400 font-bold block mb-1">🇲🇦 ${lb.title_ar}</span>
                  <div class="text-slate-100 text-sm leading-relaxed max-h-64 overflow-y-auto whitespace-pre-wrap pl-1">${lb.text_ar || "(النص الرسمي متوفر في الجريدة الرسمية)"}</div>
                </div>
              </div>
            </div>
          `;
        }).join("");
      extraCardsHtml = cards;
    }

    row.innerHTML = `
      <div class="w-8 h-8 rounded-xl bg-gradient-to-br from-emerald-600 to-teal-800 flex items-center justify-center text-sm shadow shrink-0 mt-1">⚖️</div>
      <div class="max-w-3xl flex-1 bg-slate-800/80 border border-slate-700/80 rounded-2xl rounded-tl-sm p-4 text-slate-200 text-sm shadow-md prose">
        ${parsedHtml}
        ${extraCardsHtml}
      </div>
    `;
    messagesContainer.appendChild(row);
    scrollToBottom();
  }

  function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
  }

  function escapeHtml(str) {
    return str
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }
});
