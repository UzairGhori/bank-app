document.addEventListener("DOMContentLoaded", () => {
    const API_BASE = 'http://127.0.0.1:8000';
    const loginContainer = document.getElementById("login-container");
    const dashboardContainer = document.getElementById("dashboard-container");
    const loginForm = document.getElementById("login-form");
    const logoutBtn = document.getElementById("logout-btn");
    const balanceSpan = document.getElementById("balance");
    const historyList = document.getElementById("history-list");
    const depositForm = document.getElementById("deposit-form");
    const withdrawForm = document.getElementById("withdraw-form");
    const transferForm = document.getElementById("transfer-form");

    let currentUser = null;

    // --- Event Listeners ---

    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;

        try {
            const response = await fetch(`${API_BASE}/login`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username, password }),
            });

            if (response.ok) {
                const data = await response.json();
                currentUser = username;
                // If account was auto-created, inform the user
                if (data.is_new) {
                    alert("Account created for " + username + ". You can deposit funds now.");
                }
                // If backend returned balance, update UI immediately
                if (typeof data.balance === 'number') {
                    balanceSpan.textContent = `$${data.balance.toFixed(2)}`;
                }
                showDashboard();
            } else {
                const error = await response.json();
                alert(error.detail || 'Login failed');
            }
        } catch (error) {
            console.error("Login failed:", error);
            alert("An error occurred during login.");
        }
    });

    logoutBtn.addEventListener("click", () => {
        currentUser = null;
        showLogin();
    });

    depositForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const amount = document.getElementById("deposit-amount").value;
        await handleTransaction("deposit", { amount: parseFloat(amount) });
    });

    withdrawForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const amount = document.getElementById("withdraw-amount").value;
        await handleTransaction("withdraw", { amount: parseFloat(amount) });
    });

    transferForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const recipient = document.getElementById("recipient").value;
        const amount = document.getElementById("transfer-amount").value;
        await handleTransaction("transfer", { recipient, amount: parseFloat(amount) });
    });

    // --- UI Update Functions ---

    function showDashboard() {
        loginContainer.style.display = "none";
        dashboardContainer.style.display = "block";
        updateDashboard();
    }

function showLogin() {
        loginContainer.style.display = "block";
        dashboardContainer.style.display = "none";
        document.getElementById("username").value = "";
        document.getElementById("password").value = "";
    }

    async function updateDashboard() {
        if (!currentUser) return;
        await fetchBalance();
        await fetchTransactionHistory();
    }

    async function fetchBalance() {
        try {
            const response = await fetch(`${API_BASE}/accountbalance?username=${currentUser}`);
            if (response.ok) {
                const data = await response.json();
                balanceSpan.textContent = `$${data.balance.toFixed(2)}`;
            }
        } catch (error) {
            console.error("Failed to fetch balance:", error);
        }
    }

    async function fetchTransactionHistory() {
        try {
            const response = await fetch(`${API_BASE}/transactionhistory?username=${currentUser}`);
            if (response.ok) {
                const data = await response.json();
                historyList.innerHTML = "";
                data.transaction_history.forEach(item => {
                    const li = document.createElement("li");
                    li.textContent = item;
                    historyList.appendChild(li);
                });
            }
        } catch (error) {
            console.error("Failed to fetch transaction history:", error);
        }
    }

    async function handleTransaction(endpoint, body) {
        try {
            const response = await fetch(`${API_BASE}/${endpoint}?username=${currentUser}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
            });

            const result = await response.json();
            if (response.ok) {
                alert(result.message);
                updateDashboard();
            } else {
                alert(`Error: ${result.detail}`);
            }
        } catch (error) {
            console.error(`${endpoint} failed:`, error);
            alert(`An error occurred during the ${endpoint} transaction.`);
        }
    }
});