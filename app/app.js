import { createClient } from "https://esm.sh/genlayer-js";
import { studionet } from "https://esm.sh/genlayer-js/chains";

// ---- Config ------------------------------------------------------------
const CONTRACT_ADDRESS = "0x9d8c7Fc7c1F1ec2e8D1952A128E65de3F51FC017";
const GITHUB_URL = "https://github.com/fulede9394/genlayer-outcomesettle";
const EXPLORER_URL = "https://explorer-studio.genlayer.com/address/" + CONTRACT_ADDRESS;
const WEI = 10n ** 18n;

// ---- DOM ---------------------------------------------------------------
const $ = (id) => document.getElementById(id);
const statusLine = $("status-line");

function setStatus(msg, isError = false) {
  statusLine.textContent = msg || "";
  statusLine.classList.toggle("error", !!isError);
}

// ---- Value helpers -----------------------------------------------------
function weiToGen(wei) {
  let w;
  try { w = BigInt(wei); } catch { return String(wei); }
  const whole = w / WEI;
  const frac = (w % WEI).toString().padStart(18, "0").replace(/0+$/, "");
  return frac ? `${whole}.${frac}` : `${whole}`;
}
function genToWei(text) {
  const [whole, frac = ""] = String(text).trim().split(".");
  const fracPadded = (frac + "000000000000000000").slice(0, 18);
  return BigInt(whole || "0") * WEI + BigInt(fracPadded || "0");
}
function norm(v) {
  if (typeof v === "string") {
    const t = v.trim();
    if ((t.startsWith("{") && t.endsWith("}")) || (t.startsWith("[") && t.endsWith("]"))) {
      try { return norm(JSON.parse(t)); } catch { return v; }
    }
    return v;
  }
  if (typeof v === "bigint") return v.toString();
  if (Array.isArray(v)) return v.map(norm);
  if (v && typeof v === "object") {
    const out = {};
    for (const k of Object.keys(v)) out[k] = norm(v[k]);
    return out;
  }
  return v;
}
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

// ---- Clients -----------------------------------------------------------
const readClient = createClient({ chain: studionet });
let walletAddress = null;
let writeClient = null;

async function read(fn, args = []) {
  const res = await readClient.readContract({
    address: CONTRACT_ADDRESS,
    functionName: fn,
    args,
  });
  return norm(res);
}

async function connectWallet() {
  if (!window.ethereum) {
    setStatus("No wallet found. Install MetaMask, then reload this page.", true);
    return;
  }
  try {
    const accounts = await window.ethereum.request({ method: "eth_requestAccounts" });
    walletAddress = accounts[0];
    try {
      await window.ethereum.request({
        method: "wallet_switchEthereumChain",
        params: [{ chainId: "0xF237" }], // 61999 StudioNet
      });
    } catch (switchErr) {
      if (switchErr && switchErr.code === 4902) {
        await window.ethereum.request({
          method: "wallet_addEthereumChain",
          params: [{
            chainId: "0xF237",
            chainName: "GenLayer StudioNet",
            rpcUrls: ["https://studio.genlayer.com/api"],
            nativeCurrency: { name: "GEN", symbol: "GEN", decimals: 18 },
            blockExplorerUrls: ["https://explorer-studio.genlayer.com"],
          }],
        });
      }
    }
    writeClient = createClient({
      chain: studionet,
      account: walletAddress,
      provider: window.ethereum,
    });
    $("wallet-label").textContent =
      walletAddress.slice(0, 6) + "…" + walletAddress.slice(-4);
    $("connect-btn").textContent = "Connected";
    setStatus("Wallet connected on StudioNet.");
  } catch (e) {
    setStatus("Wallet connection failed: " + (e.message || e), true);
  }
}

async function write(fn, args, valueWei, busyBtn) {
  if (!writeClient) {
    setStatus("Connect your wallet first — writes need a signature.", true);
    return null;
  }
  if (busyBtn) busyBtn.disabled = true;
  try {
    setStatus(`Sending ${fn}… confirm it in your wallet.`);
    const hash = await writeClient.writeContract({
      address: CONTRACT_ADDRESS,
      functionName: fn,
      args,
      value: valueWei ?? 0n,
    });
    setStatus(`Transaction ${String(hash).slice(0, 14)}… submitted — waiting for acceptance.`);
    await writeClient.waitForTransactionReceipt({ hash, status: "ACCEPTED" });
    setStatus(`Transaction accepted. Consensus and finalization continue in the background.`);
    return hash;
  } catch (e) {
    setStatus(`${fn} failed: ` + (e.message || e), true);
    return null;
  } finally {
    if (busyBtn) busyBtn.disabled = false;
  }
}

// ---- Rendering ---------------------------------------------------------
async function refresh() {
  try {
    const [balance, stakedWei, mCount, bCount] = await Promise.all([
      read("get_balance"),
      read("get_unresolved_wei"),
      read("get_market_count"),
      read("get_bet_count"),
    ]);
    $("stat-balance").textContent = weiToGen(balance);
    $("stat-staked").textContent = weiToGen(stakedWei);
    $("stat-markets").textContent = String(mCount);
    $("stat-bets").textContent = String(bCount);
    $("stat-contract").textContent =
      CONTRACT_ADDRESS.slice(0, 8) + "…" + CONTRACT_ADDRESS.slice(-6);

    const markets = [];
    for (let i = 0; i < Number(mCount); i++) markets.push(await read("get_market", [i]));
    $("markets").innerHTML = markets.length
      ? markets.map(marketCard).join("")
      : `<p class="muted">No markets yet. Open the first one above.</p>`;

    const bets = [];
    for (let i = 0; i < Number(bCount); i++) bets.push(await read("get_bet", [i]));
    $("bets").innerHTML = bets.length
      ? bets.map(betCard).join("")
      : `<p class="muted">No bets yet.</p>`;

    document.querySelectorAll("[data-resolve-market]").forEach((b) =>
      b.addEventListener("click", () => onResolveMarket(Number(b.dataset.resolveMarket), b)));
  } catch (e) {
    setStatus("Could not read the contract: " + (e.message || e), true);
  }
}

function marketCard(m) {
  const resolveBtn = m.status === "OPEN"
    ? `<button class="btn btn-small btn-primary" data-resolve-market="${esc(m.id)}">Resolve market</button>`
    : "";
  const evidence = m.evidence
    ? `<div class="evidence"><strong>Evidence:</strong> ${esc(m.evidence)}</div>`
    : "";
  const paid = m.status !== "OPEN"
    ? `<dt>Paid out / refunded</dt><dd>${weiToGen(m.paid_wei)} GEN</dd>`
    : "";
  return `<div class="item">
    <div class="item-head"><span class="item-title">Market #${esc(m.id)}</span>
      <span class="badge ${esc(m.status)}">${esc(m.status)}</span></div>
    <dl>
      <dt>Question</dt><dd>${esc(m.question)}</dd>
      <dt>Resolves after</dt><dd>${esc(m.resolution_date)}</dd>
      <dt>YES staked</dt><dd>${weiToGen(m.total_yes_wei)} GEN</dd>
      <dt>NO staked</dt><dd>${weiToGen(m.total_no_wei)} GEN</dd>
      ${paid}
    </dl>
    <div class="evidence"><strong>Sources:</strong><br>
      <a href="${esc(m.source_a_url)}" target="_blank" rel="noopener">Source A</a> ·
      <a href="${esc(m.source_b_url)}" target="_blank" rel="noopener">Source B</a></div>
    ${evidence}
    ${resolveBtn}
  </div>`;
}

function betCard(b) {
  return `<div class="item">
    <div class="item-head"><span class="item-title">Bet #${esc(b.id)} · ${esc(b.side)}</span>
      <span class="badge ${esc(b.side)}">${esc(b.side)}</span></div>
    <dl>
      <dt>Market</dt><dd>#${esc(b.market_id)}</dd>
      <dt>Amount</dt><dd>${weiToGen(b.amount_wei)} GEN</dd>
      <dt>Bettor</dt><dd class="mono">${esc(b.bettor)}</dd>
    </dl>
  </div>`;
}

// ---- Actions -----------------------------------------------------------
async function onCreate() {
  const question = $("m-question").value.trim();
  const date = $("m-date").value;
  const a = $("m-source-a").value.trim();
  const b = $("m-source-b").value.trim();
  if (!question || !date || !a || !b) {
    setStatus("Fill in the question, date and both sources first.", true);
    return;
  }
  const hash = await write("create_market", [question, date, a, b], 0n, $("create-btn"));
  if (hash) { setStatus("Market opened. Bets are open until the resolution date."); await refresh(); }
}

async function onBet() {
  const marketId = Number($("b-market").value);
  const side = $("b-side").value;
  const amount = $("b-amount").value;
  if (Number.isNaN(marketId) || !amount || Number(amount) <= 0) {
    setStatus("Pick a market and an amount first.", true);
    return;
  }
  const hash = await write("place_bet", [marketId, side], genToWei(amount), $("bet-btn"));
  if (hash) { setStatus(`Bet placed: ${amount} GEN on ${side}.`); await refresh(); }
}

async function onResolveMarket(marketId, btn) {
  const hash = await write("resolve_market", [marketId], 0n, btn);
  if (!hash) return;
  setStatus(`Resolving market #${marketId} — validators are fetching both sources…`);
  const deadline = Date.now() + 8 * 60 * 1000;
  while (Date.now() < deadline) {
    await new Promise((r) => setTimeout(r, 15000));
    try {
      const status = await read("get_market_status", [marketId]);
      if (status !== "OPEN") {
        setStatus(`Market #${marketId} resolved: ${status}.`);
        await refresh();
        return;
      }
    } catch { /* keep polling */ }
  }
  setStatus(`Market #${marketId} is still finalizing — refresh in a bit to see the verdict.`);
  await refresh();
}

// ---- Wire up -----------------------------------------------------------
$("connect-btn").addEventListener("click", connectWallet);
$("create-btn").addEventListener("click", onCreate);
$("bet-btn").addEventListener("click", onBet);
$("refresh-btn").addEventListener("click", refresh);
$("github-link").href = GITHUB_URL;
$("explorer-link").href = EXPLORER_URL;
refresh();
