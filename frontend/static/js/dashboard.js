// ==========================================
// E-COMMERCE MONITORING DASHBOARD
// ==========================================

const API = "/api";

let paymentChart = null;


// ==========================================
// UTILITAIRES
// ==========================================

async function fetchAPI(endpoint) {
    const response = await fetch(`${API}${endpoint}`);

    if (!response.ok) {
        throw new Error(`Erreur HTTP ${response.status}`);
    }

    const data = await response.json();

    if (data.success === false) {
        throw new Error(data.message || "Erreur API");
    }

    return data;
}

function formatNumber(value) {
    return Number(value || 0).toLocaleString("fr-FR");
}

function formatCurrency(value) {
    return Number(value || 0).toLocaleString("fr-FR", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }) + " TND";
}


// ==========================================
// CHARGEMENT DES KPI
// ==========================================

async function loadKPIs() {

    try {

        const [transactions, revenue, distribution] =
            await Promise.all([

                fetchAPI("/transactions?size=1"),

                fetchAPI("/transactions/revenue"),

                fetchAPI("/transactions/distribution")

            ]);

        const totalTransactions = transactions.total || 0;

        const successful = distribution.distribution?.success || 0;

        const failed = distribution.distribution?.failed || 0;

        const totalRevenue = revenue.total_revenue || 0;


        document.getElementById("total-transactions").textContent =
            formatNumber(totalTransactions);

        document.getElementById("total-revenue").textContent =
            formatCurrency(totalRevenue);

        document.getElementById("successful-transactions").textContent =
            formatNumber(successful);

        document.getElementById("failed-transactions").textContent =
            formatNumber(failed);


        document.getElementById("revenue-summary").textContent =
            formatCurrency(totalRevenue);

        document.getElementById("success-summary").textContent =
            formatNumber(successful);

        document.getElementById("failed-summary").textContent =
            formatNumber(failed);


        console.log("KPI chargés avec succès");

    } catch (error) {

        console.error("Erreur chargement KPI :", error);

    }
}


// ==========================================
// GRAPHIQUE DES PAIEMENTS
// ==========================================

async function loadPaymentChart() {

    try {

        const data = await fetchAPI("/transactions/distribution");

        const successful = data.distribution?.success || 0;

        const failed = data.distribution?.failed || 0;

        const ctx = document
            .getElementById("paymentChart")
            .getContext("2d");


        if (paymentChart) {
            paymentChart.destroy();
        }

        paymentChart = new Chart(ctx, {

            type: "doughnut",

            data: {

                labels: ["Réussies", "Échouées"],

                datasets: [{

                    data: [successful, failed],

                    backgroundColor: [
                        "#16a36a",
                        "#e34d59"
                    ],

                    borderWidth: 0,

                    hoverOffset: 8

                }]

            },

            options: {

                responsive: true,

                maintainAspectRatio: true,

                cutout: "70%",

                plugins: {

                    legend: {

                        position: "bottom",

                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }

                    }

                }

            }

        });

    } catch (error) {

        console.error("Erreur graphique :", error);

    }

}


// ==========================================
// MONITORING DES LOGS
// ==========================================

async function loadLogs() {

    const container = document.getElementById("log-results");

    try {

        // Récupérer les statistiques et les erreurs
        const [stats, errors] = await Promise.all([
            fetchAPI("/logs/statistics"),
            fetchAPI("/logs/errors")
        ]);

        const logs = errors.results || [];

        // Cartes statistiques
        let html = `
            <div style="
                display:grid;
                grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
                gap:15px;
                margin-top:20px;
            ">

                <div class="stat-card">
                    <h4>Total des logs</h4>
                    <h2>${formatNumber(stats.total)}</h2>
                </div>

                <div class="stat-card">
                    <h4>INFO</h4>
                    <h2 style="color:#3498db;">
                        ${formatNumber(stats.INFO)}
                    </h2>
                </div>

                <div class="stat-card">
                    <h4>WARNING</h4>
                    <h2 style="color:#f39c12;">
                        ${formatNumber(stats.WARNING)}
                    </h2>
                </div>

                <div class="stat-card">
                    <h4>ERROR</h4>
                    <h2 style="color:#e34d59;">
                        ${formatNumber(stats.ERROR)}
                    </h2>
                </div>

                <div class="stat-card">
                    <h4>CRITICAL</h4>
                    <h2 style="color:#8e44ad;">
                        ${formatNumber(stats.CRITICAL)}
                    </h2>
                </div>

            </div>

            <div style="margin-top:30px; overflow-x:auto;">

                <h3 style="margin-bottom:15px;">
                    Dernières erreurs
                </h3>

                <table>
                    <thead>
                        <tr>
                            <th>Service</th>
                            <th>Niveau</th>
                            <th>Code HTTP</th>
                            <th>Temps (ms)</th>
                            <th>Message</th>
                        </tr>
                    </thead>

                    <tbody>
        `;

        // Afficher les 10 premières erreurs
        logs.slice(0, 10).forEach(log => {

            html += `
                <tr>
                    <td>${escapeHTML(log.service || "-")}</td>

                    <td>
                        <span style="color:#e34d59;font-weight:700;">
                            ${escapeHTML(log.level || "-")}
                        </span>
                    </td>

                    <td>${log.http_status ?? "-"}</td>

                    <td>${log.response_time ?? "-"}</td>

                    <td>${escapeHTML(log.message || "-")}</td>
                </tr>
            `;

        });

        html += `
                    </tbody>
                </table>
            </div>
        `;

        container.innerHTML = html;

    } catch (error) {

        console.error("Erreur lors du chargement des logs :", error);

        container.innerHTML = `
            <p style="color:#e34d59;">
                Impossible de charger les statistiques des logs.
            </p>
        `;
    }
}


// ==========================================
// IMPORTATION CSV / JSON / TXT
// ==========================================

async function uploadFile() {

    const fileInput = document.getElementById("upload-file");

    const message = document.getElementById("upload-message");

    const file = fileInput.files[0];

    if (!file) {

        message.textContent = "Veuillez sélectionner un fichier.";

        return;

    }

    const extension = file.name.split(".").pop().toLowerCase();

    const endpoints = {

        csv: "/upload/csv",

        json: "/upload/json",

        txt: "/upload/txt"

    };

    if (!endpoints[extension]) {

        message.textContent = "Format non supporté.";

        return;

    }

    const formData = new FormData();

    formData.append("file", file);

    message.textContent = "Importation en cours...";

    try {

        const response = await fetch(
            `${API}${endpoints[extension]}`,
            {
                method: "POST",
                body: formData
            }
        );

        const result = await response.json();

        if (!response.ok || result.success === false) {

            throw new Error(result.message || "Échec de l'importation");

        }

        message.textContent =
            `Import réussi : ${result.imported_count ?? result.imported ?? 0} enregistrement(s).`;

        fileInput.value = "";

        await loadHistory();

        await loadKPIs();

        await loadLogs();

    } catch (error) {

        console.error("Erreur import :", error);

        message.textContent = "Erreur : " + error.message;

    }

}


// ==========================================
// HISTORIQUE DES IMPORTS
// ==========================================

async function loadHistory() {

    const table = document.getElementById("history-table");

    try {

        const data = await fetchAPI("/upload/history");

        const history = data.history || [];

        if (history.length === 0) {

            table.innerHTML = `
                <tr>
                    <td colspan="5">Aucun import disponible.</td>
                </tr>
            `;

            return;

        }

        table.innerHTML = "";

        history.forEach(item => {

            const row = document.createElement("tr");

            const statusColor =
                item.status === "success" ? "#16a36a" : "#e34d59";

            const date = item.import_date
                ? new Date(item.import_date).toLocaleString("fr-FR")
                : "-";

            const values = [
                item.filename || "-",
                item.file_type || "-",
                formatNumber(item.imported_count),
                item.status || "-",
                date
            ];

            values.forEach(value => {

                const cell = document.createElement("td");

                cell.textContent = value;

                row.appendChild(cell);

            });

            row.children[3].style.color = statusColor;

            row.children[3].style.fontWeight = "700";

            table.appendChild(row);

        });

    } catch (error) {

        console.error("Erreur historique :", error);

        table.innerHTML = `
            <tr>
                <td colspan="5">Impossible de charger l'historique.</td>
            </tr>
        `;

    }

}


// ==========================================
// PROTECTION CONTRE LE HTML INJECTÉ
// ==========================================

function escapeHTML(value) {

    return String(value).replace(/[&<>"']/g, character => ({

        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"

    })[character]);

}


// ==========================================
// ACTUALISATION DU DASHBOARD
// ==========================================

async function loadDashboard() {

    console.log("Actualisation du dashboard...");

    await Promise.all([

        loadKPIs(),

        loadPaymentChart(),

        loadLogs(),

        loadHistory()

    ]);

    console.log("Dashboard actualisé.");

}

// ==========================================
// RECHERCHE ET PAGINATION DES TRANSACTIONS
// ==========================================

let currentTransactionPage = 1;
const transactionLimit = 10;
let totalTransactionPages = 1;


// Charger les transactions
async function loadTransactions(page = 1) {

    const table = document.getElementById("transactions-table");
    const message = document.getElementById("transaction-message");

    const status = document.getElementById("filter-status").value;
    const payment = document.getElementById("filter-payment").value;
    const minAmount = document.getElementById("filter-min").value;
    const maxAmount = document.getElementById("filter-max").value;

    const params = new URLSearchParams();

    params.append("page", page);
    params.append("limit", transactionLimit);

    if (status) params.append("status", status);
    if (payment) params.append("payment_method", payment);
    if (minAmount !== "") params.append("min_amount", minAmount);
    if (maxAmount !== "") params.append("max_amount", maxAmount);

    table.innerHTML = `
        <tr>
            <td colspan="5">Chargement...</td>
        </tr>
    `;

    message.textContent = "";

    try {

        const data = await fetchAPI(
            `/transactions/search?${params.toString()}`
        );

        const transactions = data.results || [];

        currentTransactionPage = data.page;
        totalTransactionPages = data.total_pages || 1;

        if (transactions.length === 0) {

            table.innerHTML = `
                <tr>
                    <td colspan="5">Aucune transaction trouvée.</td>
                </tr>
            `;

        } else {

            table.innerHTML = transactions.map(transaction => {

                const id = escapeHTML(
                    transaction.transaction_id ||
                    transaction.id ||
                    "-"
                );

                const date = escapeHTML(
                    transaction.transaction_date || "-"
                );

                const amount = formatCurrency(transaction.amount);

                const statusValue = transaction.payment_status || "-";

                const statusClass =
                    statusValue === "success"
                        ? "transaction-status-success"
                        : "transaction-status-failed";

                const paymentMethod = escapeHTML(
                    transaction.payment_method || "-"
                );

                return `
                    <tr>
                        <td>${id}</td>
                        <td>${date}</td>
                        <td>${amount}</td>
                        <td class="${statusClass}">
                            ${escapeHTML(statusValue)}
                        </td>
                        <td>${paymentMethod}</td>
                    </tr>
                `;

            }).join("");

        }

        document.getElementById("page-info").textContent =
            `Page ${currentTransactionPage} / ${totalTransactionPages}
             — ${formatNumber(data.total)} transactions`;

        document.getElementById("previous-page").disabled =
            currentTransactionPage <= 1;

        document.getElementById("next-page").disabled =
            currentTransactionPage >= totalTransactionPages;

    } catch (error) {

        console.error("Erreur transactions :", error);

        table.innerHTML = `
            <tr>
                <td colspan="5">Erreur de chargement des transactions.</td>
            </tr>
        `;

        message.textContent = error.message;

    }

}


// Initialisation des filtres
function initializeTransactionFilters() {

    document.getElementById("search-transactions")
        .addEventListener("click", () => {
            loadTransactions(1);
        });

    document.getElementById("reset-filters")
        .addEventListener("click", () => {

            document.getElementById("filter-status").value = "";
            document.getElementById("filter-payment").value = "";
            document.getElementById("filter-min").value = "";
            document.getElementById("filter-max").value = "";

            loadTransactions(1);

        });

    document.getElementById("previous-page")
        .addEventListener("click", () => {

            if (currentTransactionPage > 1) {
                loadTransactions(currentTransactionPage - 1);
            }

        });

    document.getElementById("next-page")
        .addEventListener("click", () => {

            if (currentTransactionPage < totalTransactionPages) {
                loadTransactions(currentTransactionPage + 1);
            }

        });

}

// ==========================================
// NAVIGATION ENTRE LES SECTIONS
// ==========================================

function showSection(sectionId) {

    // Afficher toutes les sections du dashboard
    document.querySelectorAll(".main-content .section").forEach(section => {
        section.style.display = "block";
    });

    // Actualiser le menu actif
    document.querySelectorAll(".nav-link").forEach(link => {
        link.classList.remove("active");

        if (link.getAttribute("href") === `#${sectionId}`) {
            link.classList.add("active");
        }
    });

    // Mettre à jour l'URL
    history.replaceState(null, "", `#${sectionId}`);

    // Faire défiler vers la section sélectionnée
    const selectedSection = document.getElementById(sectionId);

    if (selectedSection) {
        selectedSection.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }
}

// ==========================================
// INITIALISATION
// ==========================================

// ==========================================
// RECHERCHE GLOBALE
// ==========================================

let globalSearchTimer = null;

// Protection contre l'injection HTML
function escapeSearchHTML(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// Afficher une catégorie de résultats
function renderSearchCategory(title, items, type) {

    if (!items || items.length === 0) {
        return "";
    }

    let html = `<div class="search-category">${title} (${items.length})</div>`;

    items.forEach(item => {

        let resultTitle = "";
        let details = "";

        if (type === "transactions") {
            resultTitle = `Transaction : ${item.transaction_id || "Sans ID"}`;

            details = [
                `Utilisateur : ${item.user_id || "—"}`,
                `Produit : ${item.product_id || "—"}`,
                item.amount != null ? `Montant : ${item.amount} TND` : "",
                `Statut : ${item.payment_status || "—"}`
            ].filter(Boolean).join(" • ");
        }

        if (type === "logs") {
            resultTitle = `${item.level || "Log"} — ${item.service || "Service inconnu"}`;

            details = [
                item.message || "",
                item.http_status ? `HTTP : ${item.http_status}` : ""
            ].filter(Boolean).join(" • ");
        }

        if (type === "history") {
            resultTitle = item.filename || "Fichier sans nom";

            details = [
                item.file_type || "",
                item.status || "",
                item.index_name || ""
            ].filter(Boolean).join(" • ");
        }

        html += `
            <button
                type="button"
                class="search-result-item"
                data-section="${type === "history" ? "history" : type}"
            >
                <span class="search-result-title">
                    ${escapeSearchHTML(resultTitle)}
                </span>
                <span class="search-result-detail">
                    ${escapeSearchHTML(details)}
                </span>
            </button>
        `;
    });

    return html;
}

// Afficher tous les résultats
function displayGlobalSearchResults(data) {

    const resultsContent = document.getElementById("search-results-content");
    const resultsCount = document.getElementById("search-results-count");
    const resultsContainer = document.getElementById("global-search-results");

    if (!resultsContent || !resultsCount || !resultsContainer) {
        return;
    }

    const results = data.results || {};

    const transactions = results.transactions || [];
    const logs = results.logs || [];
    const history = results.history || [];

    const total = transactions.length + logs.length + history.length;

    resultsCount.textContent = `${total} résultat(s)`;

    if (total === 0) {
        resultsContent.innerHTML = `
            <div class="search-empty">
                Aucun résultat trouvé.
            </div>
        `;
    } else {
        resultsContent.innerHTML =
            renderSearchCategory("Transactions", transactions, "transactions") +
            renderSearchCategory("Logs", logs, "logs") +
            renderSearchCategory("Historique des imports", history, "history");
    }

    resultsContainer.style.display = "block";

    // Navigation lorsqu'on clique sur un résultat
    resultsContent.querySelectorAll(".search-result-item").forEach(button => {

        button.addEventListener("click", () => {

            const sectionId = button.dataset.section;

            showSection(sectionId);

            if (sectionId === "transactions") {
                loadTransactions(1);
            }

            if (sectionId === "history") {
                loadHistory();
            }

            resultsContainer.style.display = "none";
        });

    });
}

// Exécuter la recherche
async function performGlobalSearch(query) {

    const resultsContainer = document.getElementById("global-search-results");
    const resultsContent = document.getElementById("search-results-content");
    const loading = document.getElementById("search-loading");

    try {

        if (loading) {
            loading.textContent = "Recherche...";
        }

        const response = await fetch(
            `${API}/search?q=${encodeURIComponent(query)}`
        );

        if (!response.ok) {
            throw new Error("Erreur lors de la recherche.");
        }

        const data = await response.json();

        if (!data.success) {
            throw new Error(data.error || "Recherche impossible.");
        }

        displayGlobalSearchResults(data);

    } catch (error) {

        console.error("Erreur recherche globale :", error);

        if (resultsContainer && resultsContent) {
            resultsContent.innerHTML = `
                <div class="search-empty">
                    Impossible d'effectuer la recherche.
                </div>
            `;

            resultsContainer.style.display = "block";
        }

    } finally {

        if (loading) {
            loading.textContent = "";
        }

    }
}

// Initialiser la barre de recherche
function initializeGlobalSearch() {

    const searchInput = document.getElementById("global-search-input");
    const resultsContainer = document.getElementById("global-search-results");

    if (!searchInput || !resultsContainer) {
        console.warn("Barre de recherche globale introuvable.");
        return;
    }

    searchInput.addEventListener("input", () => {

        const query = searchInput.value.trim();

        clearTimeout(globalSearchTimer);

        if (query.length < 2) {
            resultsContainer.style.display = "none";
            return;
        }

        globalSearchTimer = setTimeout(() => {
            performGlobalSearch(query);
        }, 350);

    });

    // Fermer les résultats avec la touche Escape
    searchInput.addEventListener("keydown", event => {

        if (event.key === "Escape") {
            resultsContainer.style.display = "none";
            searchInput.blur();
        }

    });

    // Fermer les résultats en cliquant ailleurs
    document.addEventListener("click", event => {

        if (!event.target.closest(".global-search")) {
            resultsContainer.style.display = "none";
        }

    });

}


document.addEventListener("DOMContentLoaded", () => {

    // Bouton de lancement de l'analyse des alertes
    const runAlertsButton = document.getElementById("run-alerts-btn");
    if (runAlertsButton) {
        runAlertsButton.addEventListener("click", runAlertAnalysis);
    }


    // Navigation
    document.querySelectorAll(".nav-link").forEach(link => {

        link.addEventListener("click", event => {

            const href = link.getAttribute("href");

            if (href && href.startsWith("#")) {
                event.preventDefault();

                const sectionId = href.substring(1);
                showSection(sectionId);

                if (sectionId === "overview") {
                    loadDashboard();
                }

                if (sectionId === "transactions") {
                    loadTransactions(1);
                }

                if (sectionId === "history") {
                    loadHistory();
                }

                if (sectionId === "alerts") {
                    loadAlertDashboard();
                }

            }

        });

    });

    // Initialisation
    const initialSection = window.location.hash.substring(1);
    const validSections = [
        "overview",
        "transactions",
        "logs",
        "alerts",
        "imports",
        "history",
        "kibana"
    ];

    showSection(
        validSections.includes(initialSection)
            ? initialSection
            : "overview"
    );

    loadDashboard();
    if (initialSection === "alerts") {
        loadAlertDashboard();
    }

    initializeTransactionFilters();
    loadTransactions(1);
    initializeGlobalSearch();

// ==========================================
// ALERTING DASHBOARD
// ==========================================

let alertSeverityChart = null;


// Afficher un message
function showAlertMessage(message, type = "success") {
    const element = document.getElementById("alerts-message");

    if (!element) return;

    element.textContent = message;
    element.className = type;
}


// Charger les statistiques
async function loadAlertStats() {
    try {
        const data = await fetchAPI("/alerts/stats");

        const severity = data.severity_count || {};

        document.getElementById("alerts-total").textContent =
            formatNumber(data.total_alerts);

        document.getElementById("alerts-critical").textContent =
            formatNumber(severity.Critical || 0);

        document.getElementById("alerts-high").textContent =
            formatNumber(severity.High || 0);

        document.getElementById("alerts-medium").textContent =
            formatNumber(severity.Medium || 0);

        // Graphique des sévérités
        const canvas = document.getElementById("alertSeverityChart");

        if (canvas && typeof Chart !== "undefined") {
            const values = [
                severity.Critical || 0,
                severity.High || 0,
                severity.Medium || 0,
                severity.Low || 0
            ];

            if (alertSeverityChart) {
                alertSeverityChart.destroy();
            }

            alertSeverityChart = new Chart(canvas, {
                type: "doughnut",
                data: {
                    labels: ["Critical", "High", "Medium", "Low"],
                    datasets: [{
                        data: values,
                        backgroundColor: [
                            "#dc2626",
                            "#f97316",
                            "#eab308",
                            "#3b82f6"
                        ],
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: "bottom"
                        }
                    }
                }
            });
        }

    } catch (error) {
        console.error("Erreur statistiques alertes :", error);
        showAlertMessage(
            "Impossible de charger les statistiques des alertes.",
            "error"
        );
    }
}


// Afficher les règles
async function loadAlertRules() {
    const container = document.getElementById("alert-rules-status");

    if (!container) return;

    try {
        const data = await fetchAPI("/alerts/stats");

        const implemented = data.implemented_rules || [];
        const pending = data.pending_rules || [];

        const rules = [
            { id: "A01", name: "Échecs de paiement répétés" },
            { id: "A02", name: "Transaction de montant élevé" },
            { id: "A03", name: "Erreurs HTTP serveur" },
            { id: "A04", name: "Temps de réponse élevé" },
            { id: "A05", name: "Transactions rapprochées" },
            { id: "A06", name: "Taux élevé d'annulation" }
        ];

        container.innerHTML = rules.map(rule => {
            const active = implemented.includes(rule.id);

            return `
                <div class="alert-rule-item">
                    <div>
                        <span class="alert-rule-name">
                            ${rule.id} — ${rule.name}
                        </span>
                    </div>

                    <span class="alert-rule-status ${active ? "" : "pending"}">
                        ${active ? "Implémentée" : "En attente"}
                    </span>
                </div>
            `;
        }).join("");

    } catch (error) {
        console.error("Erreur règles :", error);
        container.textContent = "Impossible de charger les règles.";
    }
}


// Charger et afficher les alertes
async function loadAlerts() {
    const tbody = document.getElementById("alerts-table");

    if (!tbody) return;

    try {
        const data = await fetchAPI("/alerts");
        const alerts = data.alerts || [];

        if (alerts.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="6">Aucune alerte détectée.</td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = alerts.map(alert => {
            const severity = String(alert.severity || "Low").toLowerCase();

            return `
                <tr>
                    <td>${escapeHTML(alert.rule_id || "-")}</td>

                    <td>${escapeHTML(alert.rule_name || "-")}</td>

                    <td>
                        <span class="alert-severity ${severity}">
                            ${escapeHTML(alert.severity || "-")}
                        </span>
                    </td>

                    <td>${escapeHTML(alert.user_id || "-")}</td>

                    <td>${escapeHTML(alert.message || "-")}</td>

                    <td>${escapeHTML(alert.detected_at || "-")}</td>
                </tr>
            `;
        }).join("");

    } catch (error) {
        console.error("Erreur chargement alertes :", error);

        tbody.innerHTML = `
            <tr>
                <td colspan="6">Erreur lors du chargement des alertes.</td>
            </tr>
        `;
    }
}


// Charger l'historique des analyses
async function loadAlertHistory() {
    const tbody = document.getElementById("alert-history-table");

    if (!tbody) return;

    try {
        const data = await fetchAPI("/alerts/history");

        const history = data.history || [];

        if (history.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="3">Aucune analyse enregistrée.</td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = history.map(item => {
            const rules = Object.keys(item.rules_count || {})
                .join(", ") || "-";

            return `
                <tr>
                    <td>${escapeHTML(item.analysis_date || "-")}</td>
                    <td>${formatNumber(item.total_alerts)}</td>
                    <td>${escapeHTML(rules)}</td>
                </tr>
            `;
        }).join("");

    } catch (error) {
        console.error("Erreur historique alertes :", error);

        tbody.innerHTML = `
            <tr>
                <td colspan="3">Erreur lors du chargement de l'historique.</td>
            </tr>
        `;
    }
}


// Lancer une nouvelle analyse
async function runAlertAnalysis() {
    const button = document.getElementById("run-alerts-btn");

    if (!button) return;

    button.disabled = true;
    button.textContent = "Analyse en cours...";

    showAlertMessage("Analyse des transactions et des logs en cours...", "loading");

    try {
        const response = await fetch(`${API}/alerts/run`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            }
        });

        if (!response.ok) {
            throw new Error(`Erreur HTTP ${response.status}`);
        }

        const data = await response.json();

        if (!data.success) {
            throw new Error(data.message || "Échec de l'analyse");
        }

        showAlertMessage(
            `Analyse terminée : ${data.total_alerts} alertes détectées.`,
            "success"
        );

        await Promise.all([
            loadAlertStats(),
            loadAlerts(),
            loadAlertRules(),
            loadAlertHistory()
        ]);

    } catch (error) {
        console.error("Erreur analyse alertes :", error);

        showAlertMessage(
            "Erreur lors de l'analyse : " + error.message,
            "error"
        );

    } finally {
        button.disabled = false;
        button.textContent = "▶ Lancer l'analyse";
    }
}


// Chargement global de la section alertes
async function loadAlertDashboard() {
    await Promise.all([
        loadAlertStats(),
        loadAlerts(),
        loadAlertRules(),
        loadAlertHistory()
    ]);
}

});
