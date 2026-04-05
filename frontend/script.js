// Format Helpers
const formatCurrency = (val) => val != null ? new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2, notation: "compact" }).format(val) : 'N/A';
const formatNumber = (val) => val != null ? new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2, notation: "compact" }).format(val) : 'N/A';
const formatPercent = (val) => val != null ? (val * 100).toFixed(2) + '%' : 'N/A';

const formatTimestamp = (ts) => {
    if (!ts) return '';
    // Handle both unix epoch and ISO string dates (YFinance started using ISO strings for nested news)
    const d = new Date(typeof ts === "string" ? ts : ts * 1000);
    return isNaN(d) ? '' : d.toLocaleDateString();
};

// Global State for Charts
let priceChartInstance = null;
let ownershipChartInstance = null;
let analystChartInstance = null;
let rawHistoryData = [];

// Trigger search on Enter
document.getElementById('searchInput').addEventListener('keypress', function(e) {
    if (e.key === 'Enter') analyzeStock();
});

async function analyzeStock() {
    const query = document.getElementById('searchInput').value.trim();
    if (!query) return;

    // UI Reset
    document.getElementById('dashboard').classList.add('hidden');
    document.getElementById('errorMsg').style.display = 'none';
    const overlay = document.getElementById('loadingOverlay');
    overlay.style.display = 'flex';

    try {
        const response = await fetch(`http://localhost:8000/api/analyze?query=${encodeURIComponent(query)}`);
        if (!response.ok) throw new Error('Stock not found or API error');
        
        const data = await response.json();
        
        populateOverview(data.overview);
        populateRisk(data.risk);
        populateAnalyst(data.analysts);
        populateFinancials(data.yoy_metrics);
        populateOwnership(data.ownership, data.overview);
        populateNews(data.news);
        
        rawHistoryData = data.history;
        renderPriceChart('1Y'); // Default timeframe

        document.getElementById('dashboard').classList.remove('hidden');
    } catch (err) {
        console.error(err);
        const errDiv = document.getElementById('errorMsg');
        errDiv.textContent = `Error: ${err.message}. Please check if the ticker is correct.`;
        errDiv.style.display = 'block';
    } finally {
        overlay.style.display = 'none';
    }
}

function populateOverview(o) {
    document.getElementById('c-name').textContent = o.name || 'Unknown';
    document.getElementById('c-ticker').textContent = o.ticker;
    document.getElementById('c-sector-industry').textContent = 
        `${o.sector || 'N/A'} | ${o.industry || 'N/A'} | ${o.country || 'N/A'}`;
    
    document.getElementById('c-price').textContent = formatCurrency(o.currentPrice);
    document.getElementById('c-mcap').textContent = formatCurrency(o.marketCap);
    document.getElementById('c-pe').textContent = formatNumber(o.peRatio);
    document.getElementById('c-eps').textContent = formatCurrency(o.eps);
    document.getElementById('c-div').textContent = o.dividendYield ? formatPercent(o.dividendYield) : 'N/A';
    document.getElementById('c-beta').textContent = formatNumber(o.beta);
    document.getElementById('c-52high').textContent = formatCurrency(o.fiftyTwoWeekHigh);
    document.getElementById('c-52low').textContent = formatCurrency(o.fiftyTwoWeekLow);
    document.getElementById('c-vol').textContent = formatNumber(o.averageVolume);
}

function populateRisk(r) {
    document.getElementById('r-dte').textContent = formatNumber(r.debtToEquity);
    document.getElementById('r-current').textContent = formatNumber(r.currentRatio);
    document.getElementById('r-quick').textContent = formatNumber(r.quickRatio);
    document.getElementById('r-beta').textContent = formatNumber(r.beta);
    document.getElementById('r-short').textContent = formatPercent(r.shortInterest);
}

function populateAnalyst(a) {
    document.getElementById('a-consensus').textContent = a.summary.consensus;
    document.getElementById('a-target').textContent = formatCurrency(a.summary.targetMeanPrice);

    const b = a.breakdown;
    if (analystChartInstance) analystChartInstance.destroy();
    
    const ctx = document.getElementById('analystChart').getContext('2d');
    analystChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Strong Buy', 'Buy', 'Hold', 'Sell', 'Strong Sell'],
            datasets: [{
                data: [b.strongBuy || 0, b.buy || 0, b.hold || 0, b.sell || 0, b.strongSell || 0],
                backgroundColor: ['#10b981', '#34d399', '#f59e0b', '#f87171', '#ef4444'],
                barPercentage: 0.6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { display: false },
                y: { display: false }
            }
        }
    });

}

function populateFinancials(metrics) {
    const tbody = document.querySelector('#financialTable tbody');
    tbody.innerHTML = '';
    
    if(!metrics || metrics.length === 0){
        tbody.innerHTML = '<tr><td colspan="10" style="text-align:center">No financial data available.</td></tr>';
        return;
    }

    // Sort by year desc
    metrics.sort((a,b) => b.year - a.year);

    for (let i = 0; i < metrics.length; i++) {
        const m = metrics[i];
        const prev = i < metrics.length - 1 ? metrics[i+1] : null;

        const getCell = (key, isCur) => {
            const val = m[key];
            let content = isCur ? formatCurrency(val) : formatNumber(val);
            if(val == null) return '<td>N/A</td>';

            // Calc YoY if possible
            if(prev && prev[key] != null && prev[key] !== 0) {
                const pct = ((val - prev[key]) / Math.abs(prev[key])) * 100;
                const cls = pct >= 0 ? 'growth-pos' : 'growth-neg';
                const sign = pct >= 0 ? '+' : '';
                content += ` <span class="${cls}" style="font-size:0.75rem">(${sign}${pct.toFixed(1)}%)</span>`;
            }
            return `<td>${content}</td>`;
        }

        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><strong>${m.year}</strong></td>
            ${getCell('revenue', true)}
            ${getCell('netIncome', true)}
            ${getCell('grossProfit', true)}
            ${getCell('operatingIncome', true)}
            ${getCell('ebitda', true)}
            ${getCell('eps', true)}
            ${getCell('freeCashFlow', true)}
            ${getCell('totalDebt', true)}
            ${getCell('totalAssets', true)}
        `;
        tbody.appendChild(tr);
    }
}

// Chart Timeframes
document.querySelectorAll('.timeframes button').forEach(btn => {
    btn.addEventListener('click', (e) => {
        document.querySelectorAll('.timeframes button').forEach(b => b.classList.remove('active'));
        e.target.classList.add('active');
        renderPriceChart(e.target.dataset.tf);
    });
});

function renderPriceChart(tf) {
    if (!rawHistoryData || rawHistoryData.length === 0) return;

    // Filter data based on TF
    const now = new Date();
    let cutoff = new Date();
    if(tf === '1W') cutoff.setDate(now.getDate() - 7);
    if(tf === '1M') cutoff.setMonth(now.getMonth() - 1);
    if(tf === '3M') cutoff.setMonth(now.getMonth() - 3);
    if(tf === '6M') cutoff.setMonth(now.getMonth() - 6);
    if(tf === '1Y') cutoff.setFullYear(now.getFullYear() - 1);
    if(tf === '5Y') cutoff.setFullYear(now.getFullYear() - 5);

    const filtered = rawHistoryData.filter(d => new Date(d.date) >= cutoff);
    const labels = filtered.map(d => d.date);
    const prices = filtered.map(d => d.price);
    const volumes = filtered.map(d => d.volume);

    if (priceChartInstance) priceChartInstance.destroy();

    const ctx = document.getElementById('priceChart').getContext('2d');
    priceChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Price',
                data: prices,
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                borderWidth: 2,
                pointRadius: 0,
                pointHitRadius: 10,
                fill: true,
                yAxisID: 'y'
            },
            {
                label: 'Volume',
                data: volumes,
                type: 'bar',
                backgroundColor: 'rgba(156, 163, 175, 0.3)',
                yAxisID: 'y1'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: { display: false },
                tooltip: { backgroundColor: '#151924', titleColor: '#fff', bodyColor: '#d1d5db', borderColor: '#2b313f', borderWidth: 1 }
            },
            scales: {
                x: { grid: { display: false, drawBorder: false }, ticks: { color: '#9ca3af', maxTicksLimit: 8 } },
                y: { grid: { color: '#2b313f' }, ticks: { color: '#9ca3af', callback: v => '₹'+v } },
                y1: { display: false, min: 0 } // Volume scale hidden visually
            }
        }
    });
}

function switchOwnTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    
    event.target.classList.add('active');
    document.getElementById('tab-' + tab).classList.add('active');
}

function populateOwnership(own, overview) {
    // Pie Chart
    if (ownershipChartInstance) ownershipChartInstance.destroy();
    const ctxPie = document.getElementById('ownershipChart').getContext('2d');
    const pInst = (own.institutionalPercent || 0) * 100;
    const pIns = (own.insiderPercent || 0) * 100;
    const pRet = own.retailPercent != null ? own.retailPercent * 100 : Math.max(0, 100 - pInst - pIns);

    ownershipChartInstance = new Chart(ctxPie, {
        type: 'doughnut',
        data: {
            labels: ['Institutions', 'Insiders', 'Public/Retail'],
            datasets: [{
                data: [pInst, pIns, pRet],
                backgroundColor: ['#2563eb', '#10b981', '#8b5cf6'],
                borderWidth: 0,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'right', labels: { color: '#d1d5db', boxWidth: 12 } }
            }
        }
    });

    // Sub Tabs
    const instBody = document.querySelector('#instTable tbody');
    instBody.innerHTML = '';
    if(own.topInstitutional && own.topInstitutional.length > 0) {
        own.topInstitutional.forEach(r => {
            const tr = document.createElement('tr');
            // Data structures from yf vary slightly. Using defensive parsing.
            const holder = r.Holder || r.Organization || r['Mutual Fund'] || r.Entity || 'N/A';
            const shares = r.Shares || 0;
            let pct = 'N/A';
            // yfinance Value column sometimes acts as share fraction, sometimes dollar.
            if(r['% Out']) pct = formatPercent(r['% Out']);
            else if (r.Value && typeof r.Value === 'number' && r.Value < 1) pct = formatPercent(r.Value); 
            else if (r['% Held']) pct = formatPercent(r['% Held']);
            
            tr.innerHTML = `<td>${holder}</td><td>${formatNumber(shares)}</td><td>${pct}</td>`;
            instBody.appendChild(tr);
        });
    } else {
        instBody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:#9ca3af; padding:1rem;">No institutional/fund holder data found for this ticker.</td></tr>';
    }

    const insBody = document.querySelector('#insiderTable tbody');
    insBody.innerHTML = '';
    if(own.insiderTransactions && own.insiderTransactions.length > 0) {
        own.insiderTransactions.forEach(r => {
            const tr = document.createElement('tr');
            const name = r['Insider Purchases'] || r['Insider'] || 'N/A';
            const shares = r.Shares ? formatNumber(r.Shares) : 'N/A';
            const txnInfo = r.Transaction || r.Position || 'Txn';
            tr.innerHTML = `<td>${name}</td><td>${txnInfo}</td><td>${shares}</td>`;
            insBody.appendChild(tr);
        });
    } else {
        insBody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:#9ca3af; padding:1rem;">No recent insider transactions recorded.</td></tr>';
    }
}

function populateNews(newsList) {
    const cont = document.getElementById('newsList');
    cont.innerHTML = '';
    
    if(!newsList || newsList.length === 0){
        cont.innerHTML = '<p style="color:#9ca3af">No recent news found.</p>';
        return;
    }

    newsList.forEach(item => {
        let sentClass = 'sent-neu';
        let badgeClass = 'bg-neu';
        if(item.sentiment === 'Positive') { sentClass = 'sent-pos'; badgeClass = 'bg-pos'; }
        if(item.sentiment === 'Negative') { sentClass = 'sent-neg'; badgeClass = 'bg-neg'; }

        const a = document.createElement('a');
        a.href = item.link || '#';
        a.target = '_blank';
        a.className = `news-item ${sentClass}`;
        
        a.innerHTML = `
            <div class="news-meta">
                <span>${item.source} • ${formatTimestamp(item.date)}</span>
                <span class="sent-badge ${badgeClass}">${item.sentiment}</span>
            </div>
            <div class="news-title">${item.headline}</div>
            <div class="news-summary">${item.summary || ''}</div>
        `;
        cont.appendChild(a);
    });
}
