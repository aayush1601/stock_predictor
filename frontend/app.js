document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const form = document.getElementById('analyze-form');
    const tickerInput = document.getElementById('ticker-input');
    const horizonSelect = document.getElementById('horizon-select');
    const marketSelect = document.getElementById('market-select');
    const submitBtn = document.getElementById('submit-btn');
    const spinner = submitBtn.querySelector('.spinner');
    const btnText = submitBtn.querySelector('.btn-text');

    const welcomeView = document.getElementById('welcome-view');
    const loadingView = document.getElementById('loading-view');
    const reportView = document.getElementById('report-view');
    const loadingStatus = document.getElementById('loading-status');
    const loadingSteps = document.querySelectorAll('.step-dot');

    // Report View DOM elements
    const reportTicker = document.getElementById('report-ticker');
    const reportCompanyName = document.getElementById('report-company-name');
    const reportDate = document.getElementById('report-date');
    const reportMarket = document.getElementById('report-market');
    const reportBenchmark = document.getElementById('report-benchmark');
    const reportRating = document.getElementById('report-rating');
    const reportElapsed = document.getElementById('report-elapsed');
    const reportDisclaimer = document.getElementById('report-disclaimer');

    // Gauges & Metrics
    const probGaugeFill = document.getElementById('prob-gauge-fill');
    const probValue = document.getElementById('prob-value');
    const probFooter = document.getElementById('prob-footer');

    const confGaugeFill = document.getElementById('conf-gauge-fill');
    const confValue = document.getElementById('conf-value');

    const riskBadge = document.getElementById('report-risk-badge');
    const riskHandle = document.getElementById('risk-handle');

    const compositeScoreText = document.getElementById('composite-score-text');
    const scoreBarFill = document.getElementById('score-bar-fill');

    // Summary & SHAP lists
    const topReasonsList = document.getElementById('top-reasons-list');
    const shapChartContainer = document.getElementById('shap-chart-container');
    const positiveSignalsList = document.getElementById('positive-signals-list');
    const negativeSignalsList = document.getElementById('negative-signals-list');
    const agentCardsContainer = document.getElementById('agent-cards-container');
    const warningsBanner = document.getElementById('warnings-banner');
    const warningsList = document.getElementById('warnings-list');

    // Set up suggested ticker buttons
    document.querySelectorAll('.suggested-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            tickerInput.value = e.target.getAttribute('data-ticker');
            form.dispatchEvent(new Event('submit'));
        });
    });

    // Form Submit Handler
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const ticker = tickerInput.value.trim().toUpperCase();
        const horizon = parseInt(horizonSelect.value, 10);
        const market = marketSelect.value;

        if (!ticker) return;

        // Switch to loading state
        welcomeView.classList.add('hidden');
        reportView.classList.add('hidden');
        loadingView.classList.remove('hidden');
        submitBtn.disabled = true;
        spinner.classList.remove('hidden');
        btnText.textContent = 'Analyzing...';

        // Animate loading steps
        let currentStep = 0;
        const stepIntervals = [
            { text: 'Planning research checklist & parsing ticker...', time: 600 },
            { text: 'Running parallel stubs: Fundamental, Valuation, Technical, and News...', time: 1000 },
            { text: 'Fusing specialist outputs through Heuristic Ensemble predictions...', time: 800 },
            { text: 'Explaining results using feature importance and driver SHAP ratings...', time: 600 }
        ];

        const updateLoadingStep = () => {
            if (currentStep >= stepIntervals.length) return;
            
            // Mark step dot active
            loadingSteps.forEach((dot, idx) => {
                if (idx === currentStep) {
                    dot.classList.add('active');
                } else if (idx < currentStep) {
                    dot.classList.add('active');
                } else {
                    dot.classList.remove('active');
                }
            });

            loadingStatus.textContent = stepIntervals[currentStep].text;
            
            setTimeout(() => {
                currentStep++;
                updateLoadingStep();
            }, stepIntervals[currentStep].time);
        };
        
        updateLoadingStep();

        try {
            const response = await fetch('/api/v1/analyze', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    ticker: ticker,
                    horizon_days: horizon,
                    market: market
                })
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'An error occurred during equity analysis.');
            }

            const data = await response.json();
            renderReport(data);
            
            // Switch to report view
            loadingView.classList.add('hidden');
            reportView.classList.remove('hidden');

        } catch (error) {
            alert(`Error: ${error.message}`);
            loadingView.classList.add('hidden');
            welcomeView.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
            spinner.classList.add('hidden');
            btnText.textContent = 'Generate Report';
        }
    });

    // Helper to calculate radial gauge offset
    const setGaugePercentage = (element, percent) => {
        const radius = 40;
        const circumference = 2 * Math.PI * radius; // 251.2
        const offset = circumference - (percent * circumference);
        element.style.strokeDashoffset = offset;
    };

    // Render report onto screen
    const renderReport = (envelope) => {
        const report = envelope.report;
        const elapsed = envelope.elapsed_ms;

        // Meta header info
        reportTicker.textContent = report.ticker;
        reportCompanyName.textContent = report.company_name || `${report.ticker} Research`;
        
        // Date parsing
        const dateObj = new Date(report.as_of);
        reportDate.textContent = dateObj.toLocaleString();
        
        reportMarket.textContent = report.market;
        reportBenchmark.textContent = report.benchmark;
        
        // Rating
        reportRating.textContent = report.prediction.rating.replace('_', ' ');
        reportRating.className = `recommendation-badge ${report.prediction.rating}`;

        // Gauges
        const prob = report.prediction.outperform_probability;
        setGaugePercentage(probGaugeFill, prob);
        probValue.textContent = `${Math.round(prob * 100)}%`;
        probFooter.textContent = `Horizon: ${report.prediction.horizon_days} days`;

        const conf = report.prediction.confidence;
        setGaugePercentage(confGaugeFill, conf);
        confValue.textContent = `${Math.round(conf * 100)}%`;

        // Risk Badge & Slider
        const risk = report.risk_level;
        riskBadge.textContent = risk;
        riskBadge.className = `risk-badge ${risk}`;
        
        let riskLeftPercent = '50%';
        if (risk === 'LOW') riskLeftPercent = '15%';
        if (risk === 'HIGH') riskLeftPercent = '85%';
        riskHandle.style.left = riskLeftPercent;

        // Composite Score & Bar
        const score = report.composite_score;
        compositeScoreText.textContent = (score >= 0 ? '+' : '') + score.toFixed(2);
        
        // Map -1 to +1 into 0% to 100%
        const scorePercentage = ((score + 1) / 2) * 100;
        scoreBarFill.style.width = `${scorePercentage}%`;

        // Executive Summary (Top reasons)
        topReasonsList.innerHTML = '';
        if (report.explanation.top_reasons && report.explanation.top_reasons.length > 0) {
            report.explanation.top_reasons.forEach((reason, index) => {
                const item = document.createElement('div');
                item.className = 'reason-item';
                item.innerHTML = `
                    <span class="reason-bullet">${index + 1}</span>
                    <span>${reason}</span>
                `;
                topReasonsList.appendChild(item);
            });
        } else {
            topReasonsList.innerHTML = '<p class="text-secondary">No summary explanation provided.</p>';
        }

        // SHAP Feature Driver chart
        shapChartContainer.innerHTML = '';
        const features = report.explanation.feature_importances;
        if (features && Object.keys(features).length > 0) {
            Object.entries(features).forEach(([name, importance]) => {
                const row = document.createElement('div');
                row.className = 'shap-row';
                
                const absImportance = Math.abs(importance);
                const widthPercent = Math.min(100, Math.round(absImportance * 100));
                const barClass = importance >= 0 ? 'positive' : 'negative';
                
                row.innerHTML = `
                    <div class="shap-label-row">
                        <span class="shap-name">${name}</span>
                        <span class="shap-value">${importance >= 0 ? '+' : ''}${importance.toFixed(2)}</span>
                    </div>
                    <div class="shap-bar-container">
                        <div class="shap-bar-fill ${barClass}" style="width: ${widthPercent}%"></div>
                    </div>
                `;
                shapChartContainer.appendChild(row);
            });
        } else {
            shapChartContainer.innerHTML = '<p class="text-secondary">No key driver importances mapped.</p>';
        }

        // Positive Drivers list
        positiveSignalsList.innerHTML = '';
        const positiveSignals = report.explanation.positive_signals || [];
        if (positiveSignals.length > 0) {
            positiveSignals.forEach(sig => {
                const card = document.createElement('div');
                card.className = 'signal-card';
                card.innerHTML = `
                    <div class="signal-card-header">
                        <span class="signal-label">${sig.label}</span>
                        <span class="signal-badge ${sig.direction}">${sig.direction}</span>
                    </div>
                    <p class="signal-detail">${sig.detail} <span class="text-muted">(Weight: ${sig.weight.toFixed(1)})</span></p>
                `;
                positiveSignalsList.appendChild(card);
            });
        } else {
            positiveSignalsList.innerHTML = '<p class="text-secondary">No bullish catalysts identified.</p>';
        }

        // Negative Drivers list
        negativeSignalsList.innerHTML = '';
        const negativeSignals = report.explanation.negative_signals || [];
        if (negativeSignals.length > 0) {
            negativeSignals.forEach(sig => {
                const card = document.createElement('div');
                card.className = 'signal-card';
                card.innerHTML = `
                    <div class="signal-card-header">
                        <span class="signal-label">${sig.label}</span>
                        <span class="signal-badge ${sig.direction}">${sig.direction}</span>
                    </div>
                    <p class="signal-detail">${sig.detail} <span class="text-muted">(Weight: ${sig.weight.toFixed(1)})</span></p>
                `;
                negativeSignalsList.appendChild(card);
            });
        } else {
            negativeSignalsList.innerHTML = '<p class="text-secondary">No bearish catalysts or warnings identified.</p>';
        }

        // Specialist Agent Cards
        agentCardsContainer.innerHTML = '';
        if (report.agent_results && report.agent_results.length > 0) {
            report.agent_results.forEach(res => {
                const card = document.createElement('div');
                card.className = 'glass-card agent-card';
                
                // Color badge based on score
                let badgeClass = 'NEUTRAL';
                if (res.score > 0.15) badgeClass = 'BULLISH';
                if (res.score < -0.15) badgeClass = 'BEARISH';
                
                // Render signals bullet items
                let signalsHTML = '';
                if (res.signals && res.signals.length > 0) {
                    signalsHTML = `
                        <div style="font-size: 0.75rem; font-weight: 700; margin-bottom: 0.3rem;">Signals:</div>
                        <ul style="list-style: none; display: flex; flex-wrap: wrap; gap: 0.3rem; margin-bottom: 0.5rem;">
                            ${res.signals.map(s => `
                                <li class="signal-badge ${s.direction}" style="font-size: 0.6rem; padding: 0.1rem 0.3rem;">${s.label}: ${s.direction}</li>
                            `).join('')}
                        </ul>
                    `;
                }

                // Render evidence lists
                let evidenceHTML = '';
                if (res.evidence && res.evidence.length > 0) {
                    evidenceHTML = `
                        <ul class="agent-evidence-list">
                            ${res.evidence.map(ev => `
                                <li>
                                    <span>🔍</span>
                                    <span>
                                        <strong>${ev.source}:</strong> ${ev.snippet || ''}
                                        ${ev.url ? `<a href="${ev.url}" target="_blank" rel="noopener">Link</a>` : ''}
                                    </span>
                                </li>
                            `).join('')}
                        </ul>
                    `;
                }

                card.innerHTML = `
                    <div>
                        <div class="agent-card-header">
                            <span class="agent-card-title">${res.agent} Agent</span>
                            <span class="agent-score-badge ${badgeClass}">Score: ${(res.score >= 0 ? '+' : '') + res.score.toFixed(2)}</span>
                        </div>
                        <p class="card-subtitle" style="margin-bottom: 0.75rem;">Confidence: ${Math.round(res.confidence * 100)}%</p>
                        <div class="agent-card-body">
                            <p>${res.summary}</p>
                            ${signalsHTML}
                        </div>
                    </div>
                    <div>
                        ${evidenceHTML}
                    </div>
                `;
                agentCardsContainer.appendChild(card);
            });
        } else {
            agentCardsContainer.innerHTML = '<p class="text-secondary">No individual agent reports generated.</p>';
        }

        // Warnings list
        warningsList.innerHTML = '';
        let hasWarnings = false;
        if (report.agent_results && report.agent_results.length > 0) {
            report.agent_results.forEach(res => {
                if (res.warnings && res.warnings.length > 0) {
                    res.warnings.forEach(warn => {
                        hasWarnings = true;
                        const li = document.createElement('li');
                        li.textContent = `[${res.agent.toUpperCase()}] ${warn}`;
                        warningsList.appendChild(li);
                    });
                }
            });
        }
        
        if (hasWarnings) {
            warningsBanner.classList.remove('hidden');
        } else {
            warningsBanner.classList.add('hidden');
        }

        // Timer/Disclaimer info
        reportElapsed.textContent = elapsed.toFixed(1);
        reportDisclaimer.textContent = report.disclaimer;
    };
});
