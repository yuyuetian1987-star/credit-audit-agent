/* global window, document, fetch, location, history */
'use strict';

/* ============================================================
   Icons (inline, no external CDN)
   ============================================================ */
const ICONS = {
	eye: '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
	clipboard: '<rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
	'git-compare': '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><path d="M11 18H8a2 2 0 0 1-2-2V9"/>',
	scale: '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
	'trending-up': '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
	'file-text': '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
	file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/>',
	shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
	package: '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
	sparkles: '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/><path d="M5 3v4"/><path d="M19 17v4"/><path d="M3 5h4"/><path d="M17 19h4"/>',
	brain: '<path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96.44 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24A2.5 2.5 0 0 1 9.5 2Z"/><path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96.44 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24A2.5 2.5 0 0 0 14.5 2Z"/>',
	play: '<polygon points="6 3 20 12 6 21 6 3"/>',
	loader: '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>',
	refresh: '<path d="M3 12a9 9 0 0 1 15-6.7L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15 6.7L3 16"/><path d="M3 21v-5h5"/>',
	download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
	'alert-triangle': '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
	'check-circle': '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
	'x-circle': '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
	clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
	cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/>',
	'bar-chart': '<line x1="12" y1="20" x2="12" y2="10"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="6" y1="20" x2="6" y2="16"/>',
	terminal: '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
	database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/><path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3"/>',
	user: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
	lock: '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
	search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
	'chevron-right': '<path d="m9 18 6-6-6-6"/>',
	'chevron-down': '<path d="m6 9 6 6 6-6"/>',
	check: '<path d="M20 6 9 17l-5-5"/>',
	x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
	circle: '<circle cx="12" cy="12" r="9"/>',
	copy: '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>'
};

function icon(name, size = 18, cls = '') {
	const body = ICONS[name] || ICONS.sparkles;
	return `<svg class="ico ${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
}

/* ============================================================
   Labels & state
   ============================================================ */
const SEV_LABEL = { critical: '严重', major: '重要', minor: '提示', info: '信息' };
const CAT_LABEL = { material: '材料核验', consistency: '一致性', compliance: '制度合规', risk: '风险分析', quality: '影像质量' };
const CONCLUSION_CLASS = { '通过': 'pass', '退回补正': 'fail', '转人工': 'manual' };
const CONCLUSION_ICON = { pass: 'shield', fail: 'alert-triangle', manual: 'user' };
const GROUP_NAMES = { A: '基础对照', B: '工具对照', C: '协作 + 门禁', D: '完整系统' };
const TABS = [
	{ id: 'overview', label: '审查总览', icon: 'file-text' },
	{ id: 'findings', label: '问题与证据', icon: 'alert-triangle' },
	{ id: 'policy', label: '制度检索', icon: 'scale' },
	{ id: 'risk', label: '财务与风险', icon: 'trending-up' },
	{ id: 'workflow', label: '工作流轨迹', icon: 'cpu' },
	{ id: 'deliver', label: '交付产物', icon: 'package' },
	{ id: 'evaluation', label: '评测看板', icon: 'bar-chart' }
];
const EVIDENCE_TYPES = {
	perception_begin: '视觉感知', perception_start: '识别材料', perception_done: '识别完成',
	perception_retry: '视觉重试', perception_complete: '感知完成', workflow_start: '启动工作流',
	stage_start: '启动阶段', stage_complete: '阶段完成', stage_error: '阶段失败',
	gate_decision: '门禁决定', gate_retry: '门禁退回', gate_manual: '门禁转人工',
	workflow_complete: '工作流完成'
};

const state = {
	overview: null,
	cases: [],
	selectedCaseId: null,
	detail: null,
	activeRun: null,
	activeRuns: [],
	activeTab: 'overview',
	findingsFilter: 'all',
	evaluations: null,
	evalLoading: false,
	loading: true,
	config: null,
	starting: false,
	pollingRunId: null,
	pollTimer: null,
	pollErrors: 0,
	ablation: 'D',
	lastPanelHtml: null,
	lastPanelTab: null,
	modal: null
};

/* ============================================================
   Utilities
   ============================================================ */
function esc(value) {
	return String(value == null ? '' : value).replace(/[&<>"']/g, (c) => ({
		'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
	}[c]));
}
function attr(value) { return esc(value).replace(/\n/g, ' '); }
function fmtInt(value) { return new Intl.NumberFormat('zh-CN').format(Number(value) || 0); }
function fmtPct(value, digits = 1) {
	if (value == null || Number.isNaN(Number(value))) return '—';
	return `${(Number(value) * 100).toFixed(digits)}%`;
}
function fmtDuration(seconds) {
	let s = Math.max(0, Number(seconds) || 0);
	if (s < 60) return `${s.toFixed(s < 10 ? 1 : 0)} 秒`;
	const m = Math.floor(s / 60);
	const r = Math.round(s % 60);
	if (m < 60) return `${m} 分 ${String(r).padStart(2, '0')} 秒`;
	return `${Math.floor(m / 60)} 小时 ${m % 60} 分`;
}
function fmtDate(value) {
	if (!value) return '—';
	const d = new Date(value);
	if (Number.isNaN(d.getTime())) return String(value);
	const p = (n) => String(n).padStart(2, '0');
	return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}
function fmtClock(value) {
	if (!value) return '';
	const d = new Date(value);
	if (Number.isNaN(d.getTime())) return String(value).slice(-8);
	const p = (n) => String(n).padStart(2, '0');
	return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}
function elapsedSince(startIso) {
	if (!startIso) return '';
	const started = new Date(startIso).getTime();
	if (!started) return '';
	return fmtDuration(Math.max(0, (Date.now() - started) / 1000));
}
function errorIconForRun(run) {
	return run && run.error ? 'x-circle' : 'alert-triangle';
}
function asyncTick() { return new Promise((resolve) => setTimeout(resolve, 0)); }

/* ============================================================
   API
   ============================================================ */
async function api(path, options = {}) {
	const opts = { ...options };
	opts.headers = { Accept: 'application/json', ...(options.headers || {}) };
	if (opts.body && typeof opts.body !== 'string') {
		opts.headers['Content-Type'] = 'application/json';
		opts.body = JSON.stringify(opts.body);
	}
	const res = await fetch(path, opts);
	const text = await res.text();
	let data = null;
	try { data = text ? JSON.parse(text) : null; } catch (_) { data = text; }
	if (!res.ok) {
		const detail = data && data.detail;
		let message = `请求失败（${res.status}）`;
		if (typeof detail === 'string') message = detail;
		else if (detail && detail.message) message = detail.message;
		const error = new Error(message);
		error.status = res.status;
		error.detail = detail;
		throw error;
	}
	return data;
}

function toast(message, type = 'info') {
	const root = document.getElementById('toastRoot');
	if (!root) return;
	const el = document.createElement('div');
	el.className = `toast ${type}`;
	el.innerHTML = `${icon(type === 'success' ? 'check-circle' : type === 'error' ? 'alert-triangle' : 'sparkles', 17)}<span>${esc(message)}</span>`;
	root.appendChild(el);
	setTimeout(() => {
		el.style.opacity = '0';
		el.style.transform = 'translateY(6px)';
		el.style.transition = 'opacity .25s ease, transform .25s ease';
		setTimeout(() => el.remove(), 280);
	}, 4200);
}

/* ============================================================
   Data selectors
   ============================================================ */
function getSelectedCase() {
	return state.cases.find((c) => c.case_id === state.selectedCaseId) || null;
}
function activeForSelected() {
	return state.activeRun && state.activeRun.case_id === state.selectedCaseId ? state.activeRun : null;
}
function isRunLive(run) {
	return Boolean(run && (run.status === 'queued' || run.status === 'running'));
}
function isCaseLive(caseId) {
	if ((state.activeRuns || []).some((r) => r.case_id === caseId && isRunLive(r))) return true;
	return Boolean(state.activeRun && state.activeRun.case_id === caseId && isRunLive(state.activeRun));
}
function anyActiveRun() {
	return (state.activeRuns || []).some(isRunLive) || isRunLive(state.activeRun) || Boolean(state.starting);
}
function currentResult() {
	const run = activeForSelected();
	if (run) return run.result || null;
	return state.detail ? state.detail.latest : null;
}
function currentStages() {
	const run = activeForSelected();
	if (run && Array.isArray(run.stages) && run.stages.length) return run.stages;
	const res = currentResult();
	if (res && Array.isArray(res.stages) && res.stages.length) return res.stages;
	const meta = (state.overview && state.overview.stages) || [];
	return meta.map((s) => ({ ...s, status: 'pending', summary: '', duration: 0, error: null, retries: 0 }));
}
function stageMetaMap() {
	const map = {};
	for (const s of ((state.overview && state.overview.stages) || [])) map[s.stage] = s;
	return map;
}
function stageLabel(stage) {
	const meta = stageMetaMap()[stage];
	return meta ? meta.label : String(stage || '');
}
function collectFindings(res) {
	if (!res) return [];
	if (Array.isArray(res.findings)) return res.findings;
	const so = res.stage_outputs || {};
	return ['material', 'consistency', 'policy', 'risk'].flatMap((s) => (so[s] && so[s].findings) || []);
}
function evidenceRate(findings, res) {
	if (!findings.length) {
		return res && (res.conclusion || (res.report && res.report.opinion_markdown)) ? 1 : null;
	}
	const withEvidence = findings.filter((f) => Array.isArray(f.evidence) && f.evidence.length > 0).length;
	return withEvidence / findings.length;
}
function artifactAvailable(key) {
	return Boolean(state.detail && state.detail.artifacts && state.detail.artifacts[key]);
}
function artifactUrl(caseId, key) {
	return `/api/cases/${encodeURIComponent(caseId)}/artifacts/${key}`;
}

/* ============================================================
   Render: sidebar / topbar / alert
   ============================================================ */
function renderSidebar() {
	const engine = document.getElementById('engineCard');
	const list = document.getElementById('caseList');
	const count = document.getElementById('caseCount');
	const cfg = state.config || {};
	const ready = Boolean(cfg.ready);
	if (engine) {
		engine.innerHTML = `
			<div class="engine-top">
				<div class="engine-mark">DS</div>
				<div class="engine-name">DeepSeek Engine</div>
				<div class="engine-state ${ready ? 'ok' : 'warn'}">${ready ? 'API 就绪' : '待配置 Key'}</div>
			</div>
			<div class="engine-row"><span>推理模型</span><b title="${attr(cfg.reasoning_model || '未配置')}">${esc(cfg.reasoning_model || '未配置')}</b></div>
			<div class="engine-row"><span>视觉模型</span><b title="${attr(cfg.vision_model || '未配置')}">${esc(cfg.vision_model || '未配置')}</b></div>
			<div class="engine-row"><span>调用方式</span><b>OpenAI 兼容 API</b></div>
		`;
	}
	if (count) count.textContent = `${state.cases.length} 套`;
	if (list) {
		const previousScroll = list.scrollLeft;
		list.innerHTML = state.cases.map((c) => {
			const live = isCaseLive(c.case_id);
			const latest = c.latest;
			let badge = '<span class="case-badge none">未审查</span>';
			if (live) {
				badge = '<span class="case-badge running"><span class="case-spinner"></span>审查中</span>';
			} else if (latest) {
				if (latest.status === 'failed') {
					badge = '<span class="case-badge fail">失败</span>';
				} else if (latest.conclusion) {
					const cls = CONCLUSION_CLASS[latest.conclusion] || 'none';
					badge = `<span class="case-badge ${cls}">${esc(latest.conclusion)}</span>`;
				}
			}
			const amount = c.apply_amount_wan != null ? `${c.apply_amount_wan} 万` : '';
			const metaParts = [c.guarantee_type, c.customer_type, amount].filter(Boolean);
			return `
				<button class="case-item ${c.case_id === state.selectedCaseId ? 'active' : ''}" type="button" data-case-id="${attr(c.case_id)}" title="查看 ${attr(c.case_id)} 审查档案">
					<div class="case-item-top"><span class="case-code">${esc(c.case_id)}</span>${badge}</div>
					<div class="case-item-title">${esc(c.loan_type)}</div>
					<div class="case-item-meta">${esc(metaParts.join(' · '))}</div>
				</button>`;
		}).join('');
		list.scrollLeft = previousScroll;
	}
}

function renderConfigAlert() {
	const slot = document.getElementById('configAlert');
	if (!slot) return;
	const cfg = state.config;
	if (!cfg || cfg.ready) { slot.innerHTML = ''; return; }
	slot.innerHTML = `
		<div class="alert alert-error">
			<span>${icon('lock', 19)}</span>
			<div>
				<div class="alert-title">DeepSeek API 尚未就绪，审查启动按钮已禁用</div>
				<div>${esc(cfg.error || '请检查 DeepSeek 配置')} 请在项目根目录的 <code>.env</code> 中设置 <code>DEEPSEEK_API_KEY</code>，然后重启工作台服务。</div>
			</div>
		</div>`;
}

function updateRunButton() {
	const btn = document.getElementById('runBtn');
	const text = document.getElementById('runBtnText');
	const iconEl = document.getElementById('runBtnIcon');
	const select = document.getElementById('ablationSelect');
	if (!btn || !text || !iconEl) return;
	const cfg = state.config || {};
	const active = anyActiveRun();
	const selectedCaseActive = isCaseLive(state.selectedCaseId);
	const disabled = !cfg.ready || active || state.starting;
	btn.disabled = disabled;
	if (select) select.disabled = active || state.starting;
	let label = '启动 DeepSeek 智审';
	if (active) {
		if (selectedCaseActive) {
			const run = activeForSelected();
			label = run && run.status === 'queued' ? '排队中…' : 'DeepSeek 审查中…';
		} else {
			label = '已有任务执行中';
		}
	} else if (state.starting) {
		label = '正在提交任务…';
	}
	text.textContent = label;
	iconEl.innerHTML = icon(active || state.starting ? 'loader' : 'play', 16, active || state.starting ? 'spin' : '');
	btn.title = !cfg.ready ? (cfg.error || 'DeepSeek API 未就绪') : (active ? '当前有任务正在执行，请等待完成' : '使用配置的 DeepSeek 模型启动本次审查');
}

/* ============================================================
   Render: hero / metrics / pipeline
   ============================================================ */
function renderHero() {
	const host = document.getElementById('caseHero');
	if (!host) return;
	const summary = getSelectedCase();
	const detailCase = state.detail && state.detail.case ? state.detail.case : null;
	const c = detailCase || summary;
	if (!c) { host.innerHTML = ''; return; }
	const liveRun = activeForSelected();
	const res = currentResult();
	const latest = state.detail ? state.detail.latest : null;
	const live = isRunLive(liveRun);
	const failedRun = liveRun && liveRun.status === 'failed' && !live ? liveRun : null;
	const memory = state.detail ? state.detail.memory : null;
	const historyCount = memory && Array.isArray(memory.history) ? memory.history.length : 0;

	let statusClass = 'pending';
	let statusText = '待审查';
	let statusIcon = 'clock';
	let showSpin = false;
	if (live) {
		statusClass = 'running'; statusText = liveRun.status === 'queued' ? '排队中' : 'DeepSeek 审查中'; statusIcon = 'loader'; showSpin = true;
	} else if (failedRun) {
		statusClass = 'failed'; statusText = '审查失败'; statusIcon = 'x-circle';
	} else if ((res && res.status === 'failed') || (latest && latest.status === 'failed')) {
		statusClass = 'failed'; statusText = '审查失败'; statusIcon = 'x-circle';
	} else if (res && res.conclusion) {
		const conclusion = res.conclusion;
		statusClass = CONCLUSION_CLASS[conclusion] || 'pending';
		statusText = conclusion;
		statusIcon = CONCLUSION_ICON[statusClass] || 'shield';
	}

	let lastText = '尚未运行 DeepSeek 审查';
	if (live) {
		lastText = liveRun.status === 'queued' ? '任务正在等待前序任务完成' : `已用时 ${elapsedSince(liveRun.started_at || liveRun.created_at)}`;
	} else if (failedRun) {
		lastText = `本次运行失败 · ${fmtDate(failedRun.completed_at)}${failedRun.error ? ` · ${failedRun.error}` : ''}`;
	} else if (latest) {
		if (latest.status === 'failed') {
			lastText = `最近一次运行失败 · ${fmtDate(latest.completed_at)}`;
		} else {
			const dur = latest.duration_seconds != null ? ` · 耗时 ${fmtDuration(latest.duration_seconds)}` : '';
			lastText = `${fmtDate(latest.completed_at)} 完成${dur}`;
		}
	}
	const modelChip = (state.config && state.config.reasoning_model) || 'deepseek-flash';
	const tagParts = [
		`<span class="pill blue">${esc(c.loan_type || '—')}</span>`,
		`<span class="pill">${esc(c.guarantee_type || '—')}担保</span>`,
		`<span class="pill">${esc(c.customer_type || '—')}客户</span>`,
		`<span class="pill purple">DeepSeek 多智能体</span>`
	].join('');
	const facts = [
		['客户号', c.cust_no || '—'],
		['申请金额', c.apply_amount_wan != null ? `${c.apply_amount_wan} 万元` : '—'],
		['申请期限', c.apply_term_months != null ? `${c.apply_term_months} 个月` : '—'],
		['审查日期', c.review_date || '—'],
		['材料', `${(c.docs || []).length} 份`]
	].map(([label, value]) => `<div class="fact"><span class="fact-label">${esc(label)}</span><span class="fact-value">${esc(value)}</span></div>`).join('');
	const lastBlock = live
		? `<div class="hero-running">${esc(liveRun.message || 'DeepSeek 正在执行审查')}</div>`
		: `<div class="hero-last">${esc(lastText)}${latest && latest.ablation ? ` · 消融组 ${esc(latest.ablation)}` : ''}${live ? '' : `<br>客户记忆：${historyCount ? `历史送审 ${historyCount} 次` : '首次送审'}`}</div>`;
	host.innerHTML = `
		<div class="hero-main">
			<div class="hero-eyebrow">
				<span>当前样本</span>
				<span class="status-pill ${statusClass}">${icon(statusIcon, 13, showSpin ? 'spin' : '')} ${esc(statusText)}</span>
			</div>
			<h2 class="hero-title"><span class="hero-code">${esc(c.case_id)}</span>${esc(c.loan_type || '授信档案')}</h2>
			<div class="hero-tags">${tagParts}</div>
			<div class="hero-facts">${facts}</div>
		</div>
		<div class="hero-side">
			<div class="hero-model"><span class="hero-model-mark">DS</span> DeepSeek 驱动 <span class="pill" style="margin-left:2px">${esc(modelChip)}</span></div>
			${lastBlock}
		</div>`;
}

function renderMetrics() {
	const host = document.getElementById('metricsGrid');
	if (!host) return;
	const liveRun = activeForSelected();
	const res = currentResult();
	const findings = collectFindings(res);
	const reportReady = Boolean(res && (res.conclusion || (res.report && res.report.opinion_markdown)));
	const failedRun = liveRun && liveRun.status === 'failed' && !isRunLive(liveRun) && !res ? liveRun : null;
	const failed = Boolean(failedRun || (res && res.status === 'failed'));
	const conclusion = failed ? '审查失败' : reportReady ? (res.conclusion || (res.report && res.report.conclusion) || '审查中') : (isRunLive(liveRun) ? '审查中' : '待审查');
	const conclusionCls = failed ? 'fail' : (CONCLUSION_CLASS[conclusion] || (isRunLive(liveRun) ? 'running' : ''));
	const critical = findings.filter((f) => f.severity === 'critical').length;
	const major = findings.filter((f) => f.severity === 'major').length;
	const ev = evidenceRate(findings, reportReady ? res : null);
	const usage = (res && res.usage) || {};
	const calls = Number(usage.calls) || 0;
	const totalTokens = Number(usage.total_tokens) || 0;
	const conclusionSub = failed ? ((res && res.error) || (failedRun && failedRun.error) || 'DeepSeek 调用失败，请查看工作流轨迹或重试') : isRunLive(liveRun) ? (liveRun.message || '正在执行') : (conclusion === '待审查' ? '等待启动 DeepSeek 审查' : 'DeepSeek 多智能体结论');
	const findingsValue = findings.length ? String(findings.length) : (reportReady ? '0' : '—');
	const findingsSub = findings.length ? `${critical} 严重 · ${major} 重要` : (reportReady ? '未发现需补正的问题' : '等待材料与合规结论');
	const evValue = ev == null ? '—' : fmtPct(ev, 0);
	const evSub = findings.length ? `${findings.filter((f) => Array.isArray(f.evidence) && f.evidence.length).length} / ${findings.length} 条结论带证据` : (reportReady ? '全部结论均有证据链' : '等待审查结果');
	const tokenValue = totalTokens ? fmtInt(totalTokens) : (isRunLive(liveRun) || state.starting ? '调用中' : '—');
	const tokenSub = calls ? `${fmtInt(calls)} 次 DeepSeek 模型调用` : (isRunLive(liveRun) ? '正在调用 DeepSeek' : '按模型用量统计');

	host.innerHTML = `
		<div class="metric-card">
			<div class="metric-icon blue">${icon('shield', 19)}</div>
			<div class="metric-body"><div class="metric-label">审查结论</div><div class="metric-value ${conclusionCls}">${esc(conclusion)}</div><div class="metric-sub" title="${attr(conclusionSub)}">${esc(conclusionSub)}</div></div>
		</div>
		<div class="metric-card">
			<div class="metric-icon purple">${icon('alert-triangle', 19)}</div>
			<div class="metric-body"><div class="metric-label">问题与风险</div><div class="metric-value">${esc(findingsValue)}</div><div class="metric-sub">${esc(findingsSub)}</div></div>
		</div>
		<div class="metric-card">
			<div class="metric-icon green">${icon('check-circle', 19)}</div>
			<div class="metric-body"><div class="metric-label">证据完整率</div><div class="metric-value">${esc(evValue)}</div><div class="metric-sub">${esc(evSub)}</div></div>
		</div>
		<div class="metric-card">
			<div class="metric-icon cyan">${icon('cpu', 19)}</div>
			<div class="metric-body"><div class="metric-label">Token 消耗</div><div class="metric-value">${esc(tokenValue)}</div><div class="metric-sub">${esc(tokenSub)}</div></div>
		</div>`;
}

function stageStatusIcon(status) {
	if (status === 'done') return icon('check', 13);
	if (status === 'running') return icon('loader', 13, 'spin');
	if (status === 'failed') return icon('x', 13);
	if (status === 'retry') return icon('refresh', 13);
	return icon('circle', 13);
}

function renderPipeline() {
	const host = document.getElementById('pipeline');
	if (!host) return;
	const stages = currentStages();
	const liveRun = activeForSelected();
	const res = currentResult();
	const live = isRunLive(liveRun);
	const failedRun = liveRun && liveRun.status === 'failed' && !res ? liveRun : null;
	const doneCount = stages.filter((s) => s.status === 'done').length;
	let progress = live ? Number(liveRun.progress) || 0 : (stages.length ? doneCount / stages.length * 100 : 0);
	if (res && res.status === 'completed') progress = 100;
	progress = Math.max(0, Math.min(100, progress));
	const bar = document.getElementById('progressBar');
	const label = document.getElementById('progressLabel');
	if (bar) {
		bar.style.width = `${progress}%`;
		bar.classList.toggle('running', live);
	}
	if (label) label.textContent = `${Math.round(progress)}%`;
	const sub = document.getElementById('pipelineSub');
	if (sub) {
		const model = (state.config && state.config.reasoning_model) || 'DeepSeek';
		const suffix = live ? ` · 正在执行${liveRun.current_stage ? ` ${stageLabel(liveRun.current_stage)}` : ''}` : (res ? ' · 点击任一阶段查看执行轨迹' : ' · 等待启动');
		sub.textContent = `8 个智能体阶段 · ${model} 驱动${suffix}`;
	}
	host.innerHTML = stages.map((s, idx) => {
		const status = s.status || 'pending';
		const summaryText = status === 'pending'
			? '等待执行'
			: (s.summary || (status === 'running' ? 'DeepSeek 正在执行…' : status === 'failed' ? (s.error || '执行失败') : ''));
		return `
			<button type="button" class="stage-node status-${attr(status)}" data-stage="${attr(s.stage)}" title="${attr((s.description || s.label || '') + (summaryText ? ' · ' + summaryText : ''))}">
				<span class="stage-node-top">
					<span class="stage-icon">${icon(s.icon || 'sparkles', 17)}</span>
					<span class="stage-status-badge">${stageStatusIcon(status)}</span>
				</span>
				<span class="stage-label">${esc(s.label || s.name || s.stage)}</span>
				<span class="stage-short">${esc(s.short || s.stage || '')}</span>
				<span class="stage-summary">${esc(summaryText || (idx === 0 ? '扫描件识读与任务规划' : '等待执行'))}</span>
			</button>`;
	}).join('');

	const strip = document.getElementById('liveStrip');
	if (!strip) return;
	if (liveRun) {
		const queued = liveRun.status === 'queued';
		const failed = liveRun.status === 'failed';
		const msg = liveRun.message || (queued ? '任务已进入 DeepSeek 审查队列' : 'DeepSeek 多智能体正在协作执行');
		strip.className = `live-strip ${failed ? 'failed' : queued ? '' : 'active'}`.trim();
		strip.innerHTML = `${queued ? icon('clock', 16) : failed ? icon('alert-triangle', 16) : '<span class="spinner"></span>'}<span class="live-message" title="${attr(msg)}">${esc(msg)}</span><span class="live-time">${queued ? '排队中' : (failed ? '' : elapsedSince(liveRun.started_at || liveRun.created_at))}</span>`;
	} else if (res && res.status === 'failed') {
		const msg = res.error || 'DeepSeek 审查失败，请查看工作流轨迹或重试';
		strip.className = 'live-strip failed';
		strip.innerHTML = `${icon('alert-triangle', 16)}<span class="live-message">${esc(msg)}</span>`;
	} else if (failedRun) {
		const msg = failedRun.error || 'DeepSeek 审查失败，请查看工作流轨迹或重试';
		strip.className = 'live-strip failed';
		strip.innerHTML = `${icon('alert-triangle', 16)}<span class="live-message">${esc(msg)}</span>`;
	} else if (res && res.status === 'completed') {
		strip.className = 'live-strip';
		const gateReason = res.gate && res.gate.reason ? ` · 门禁：${res.gate.reason}` : '';
		strip.innerHTML = `${icon('check-circle', 16)}<span class="live-message" title="${attr(gateReason)}">DeepSeek 审查已完成${esc(gateReason)}</span><span class="live-time">${esc(fmtDuration(res.duration_seconds))}</span>`;
	} else {
		const docs = state.detail && state.detail.case ? (state.detail.case.docs || []).length : getSelectedCase() ? getSelectedCase().doc_count : 0;
		strip.className = 'live-strip';
		strip.innerHTML = `<span class="live-dot"></span><span class="live-message">流水线就绪 · 启动后 DeepSeek Vision 将先逐份识别 ${esc(docs)} 份材料，再进入多智能体协作审查</span>`;
	}
}

/* ============================================================
   Render: tabs & panel
   ============================================================ */
function renderTabs() {
	const host = document.getElementById('tabs');
	if (!host) return;
	const res = currentResult();
	const findings = collectFindings(res);
	const clauseCount = new Set(findings.map((f) => f.clause_no).filter(Boolean)).size;
	const groups = state.evaluations && state.evaluations.summary ? Object.keys(state.evaluations.summary).length : 0;
	const badgeFor = (id) => {
		if (id === 'findings' && findings.length) return `<span class="tab-badge">${findings.length}</span>`;
		if (id === 'policy' && clauseCount) return `<span class="tab-badge">${clauseCount}</span>`;
		if (id === 'evaluation' && groups) return `<span class="tab-badge">${groups}</span>`;
		if (id === 'deliver' && res && res.delivery && res.delivery.validation) {
			const ok = Object.values(res.delivery.validation).filter(Boolean).length;
			if (ok) return `<span class="tab-badge">${ok}/${Object.keys(res.delivery.validation).length}</span>`;
		}
		return '';
	};
	host.innerHTML = TABS.map((t) => `<button type="button" class="tab ${state.activeTab === t.id ? 'active' : ''}" data-tab="${t.id}">${icon(t.icon, 15)}<span>${t.label}</span>${badgeFor(t.id)}</button>`).join('');
}

function renderPanel() {
	const host = document.getElementById('panel');
	if (!host) return;
	let html = '';
	if (!state.overview) {
		html = `<div class="loading-screen"><div class="loading-ring"></div><div>正在加载 DeepSeek 授信审查工作台…</div></div>`;
	} else if (!state.selectedCaseId) {
		html = emptyState('folder', '暂无审查样本', '请先生成模拟样本：python src/main.py samples');
	} else if (state.activeTab === 'overview') {
		html = renderOverviewPanel();
	} else if (state.activeTab === 'findings') {
		html = renderFindingsPanel();
	} else if (state.activeTab === 'policy') {
		html = renderPolicyPanel();
	} else if (state.activeTab === 'risk') {
		html = renderRiskPanel();
	} else if (state.activeTab === 'workflow') {
		html = renderWorkflowPanel();
	} else if (state.activeTab === 'deliver') {
		html = renderDeliverPanel();
	} else if (state.activeTab === 'evaluation') {
		html = renderEvaluationPanel();
	}
	if (state.lastPanelHtml === html && state.lastPanelTab === state.activeTab) return;
	host.innerHTML = html;
	state.lastPanelHtml = html;
	state.lastPanelTab = state.activeTab;
}

/* ============================================================
   Shared components
   ============================================================ */
function emptyState(iconName, title, text) {
	return `<div class="empty-state"><div class="empty-icon">${icon(iconName, 24)}</div><div class="empty-title">${esc(title)}</div><div class="empty-text">${esc(text)}</div></div>`;
}

function severityBadge(severity) {
	const s = severity || 'info';
	return `<span class="badge badge-${esc(s)}">${esc(SEV_LABEL[s] || s)} ${esc(s)}</span>`;
}

function conclusionBanner(conclusion, summary, clsOverride, actionsHtml = '') {
	const cls = clsOverride || CONCLUSION_CLASS[conclusion] || 'running';
	const iconName = cls === 'pass' ? 'shield' : cls === 'fail' ? 'alert-triangle' : cls === 'manual' ? 'user' : 'sparkles';
	const label = cls === 'running' ? 'DeepSeek 审查中' : '审查结论';
	return `
		<div class="conclusion-banner ${cls}">
			<div class="conclusion-icon">${icon(iconName, 24)}</div>
			<div class="conclusion-main">
				<div class="conclusion-label">${label}</div>
				<div class="conclusion-value">${esc(conclusion)}</div>
				<div class="conclusion-text">${esc(summary || '')}</div>
			</div>
			${actionsHtml ? `<div class="conclusion-actions">${actionsHtml}</div>` : ''}
		</div>`;
}

function findingCard(f) {
	const sev = f.severity || 'info';
	const evidence = Array.isArray(f.evidence) ? f.evidence : [];
	const evidenceHtml = evidence.length
		? `<div class="evidence-list">${evidence.map((ev) => `
			<div class="evidence-item">
				<div class="evidence-head">${icon('file', 13)}<span class="evidence-file">${esc(ev.file || '未知来源')}</span><span class="evidence-page">第 ${esc(ev.page || 1)} 页</span></div>
				<div class="evidence-quote">${esc(ev.quote || '（无引文）')}</div>
			</div>`).join('')}</div>`
		: '';
	const clauseHtml = f.clause_quote
		? `<div class="clause-box"><div class="clause-box-title">${icon('scale', 13)} 依据 ${esc(f.clause_no || '制度条款')}</div><div class="clause-box-text">${esc(f.clause_quote)}</div></div>`
		: '';
	const tagHtml = f.tag ? `<span class="finding-tag"># ${esc(f.tag)}</span>` : '';
	return `
		<article class="finding-card ${esc(sev)}">
			<div class="finding-head">
				${severityBadge(sev)}
				<span class="badge badge-gray">${esc(CAT_LABEL[f.category] || f.category || '审查结论')}</span>
				${tagHtml}
				<span class="finding-id">${esc(f.id || '')}</span>
			</div>
			<h3 class="finding-title">${esc(f.title || '未命名结论')}</h3>
			<p class="finding-detail">${esc(f.detail || '')}</p>
			${evidenceHtml}${clauseHtml}
		</article>`;
}

function docItem(doc, caseId, index = 0) {
	const quality = doc.quality === 'clear' ? 'badge-success' : 'badge-amber';
	const qualityLabel = doc.quality === 'clear' ? '清晰' : '模糊';
	const confidence = Number(doc.confidence || 0);
	const fields = Array.isArray(doc.fields) ? doc.fields : [];
	const fieldHtml = fields.length
		? fields.map((f) => `<div class="field-chip"><b>${esc(f.name)}</b><span>${esc(f.value)}</span></div>`).join('')
		: '<span class="muted small">暂无可展示字段</span>';
	const scan = doc.scan_available
		? `<div class="doc-body-actions"><button type="button" class="btn btn-soft btn-sm" data-scan-case="${attr(caseId)}" data-scan-file="${attr(doc.file_id)}" data-scan-label="${attr(doc.doc_type || '材料')}">${icon('eye', 14)} 查看扫描件</button></div>`
		: '';
	return `
		<details class="doc-item" ${index === 0 ? 'open' : ''}>
			<summary>
				<span class="doc-icon">${icon('file-text', 16)}</span>
				<span class="doc-main"><span class="doc-name">${esc(doc.doc_type || '材料')}</span><span class="doc-file">${esc(doc.filename || '')}</span></span>
				<span class="doc-flags">
					<span class="badge ${quality}">${esc(qualityLabel)}</span>
					<span class="badge badge-gray">${Math.round(confidence * 100)}%</span>
					<span class="badge ${doc.has_seal ? 'badge-success' : 'badge-info'}">${doc.has_seal ? '已盖章' : '无印章'}</span>
					<span class="badge ${doc.has_signature ? 'badge-success' : 'badge-info'}">${doc.has_signature ? '已签名' : '无签名'}</span>
				</span>
				<span class="doc-arrow">${icon('chevron-right', 15)}</span>
			</summary>
			<div class="doc-body">
				<div class="field-grid">${fieldHtml}</div>
				${scan}
			</div>
		</details>`;
}

function renderDossier(caseId, c, liveRun) {
	const profile = c.profile || {};
	const required = Array.isArray(profile.required) ? profile.required : [];
	const docs = Array.isArray(c.docs) ? c.docs : [];
	const missingCount = required.filter((req) => !docs.some((d) => d.doc_type === req.doc_type)).length;
	const docsHtml = docs.length
		? `<div class="doc-list">${docs.map((d, i) => docItem(d, caseId, i)).join('')}</div>`
		: emptyState('folder', '档案暂无材料', '该样本未包含可识别材料。');
	const checkHtml = required.length
		? required.map((req) => {
			const found = docs.find((d) => d.doc_type === req.doc_type);
			const metaParts = [];
			if (req.min_pages) metaParts.push(`≥ ${req.min_pages} 页`);
			if (req.need_seal) metaParts.push('需盖章');
			if (req.need_signature) metaParts.push('需签名');
			if (req.check_expiry) metaParts.push('查有效期');
			if (req.recent_months) metaParts.push(`流水 ≥ ${req.recent_months} 月`);
			return `<div class="check-item ${found ? 'ok' : 'missing'}">
				<span class="check-dot">${icon(found ? 'check' : 'x', 12)}</span>
				<span class="check-main"><span class="check-name">${esc(req.doc_type)}</span><span class="check-meta">${esc(metaParts.join(' · ') || '基础材料要求')}</span></span>
				<span class="check-state">${found ? '已提交' : '缺失'}</span>
			</div>`;
		}).join('')
		: '<div class="muted small">未找到上报清单配置</div>';
	const models = (state.config && state.config.reasoning_model) || 'deepseek-flash';
	const live = Boolean(liveRun && isRunLive(liveRun));
	const missingHint = missingCount ? `<span class="badge badge-red">缺失 ${missingCount} 项必备材料</span>` : `<span class="badge badge-success">清单齐全</span>`;
	const startBtn = `<button type="button" class="btn btn-primary" data-action="run" ${(!state.config || !state.config.ready || anyActiveRun() || state.starting) ? 'disabled' : ''}>${icon(anyActiveRun() ? 'loader' : 'play', 16, anyActiveRun() ? 'spin' : '')} ${anyActiveRun() ? (isCaseLive(caseId) ? 'DeepSeek 审查中…' : '已有任务执行中') : '启动 DeepSeek 智审'}</button>`;
	return `
		<div class="pre-grid">
			<div class="card">
				<div class="card-head">
					<div><h3 class="card-title">${icon('folder', 17)} 受理档案 <span class="badge badge-gray">${docs.length} 份材料</span></h3><p class="card-sub">文件名、页数、影像质量与字段来自 DeepSeek Vision 感知</p></div>
					${missingHint}
				</div>
				${docsHtml}
			</div>
			<div class="stack">
				<div class="card">
					<div class="card-head">
						<div><h3 class="card-title">${icon('clipboard', 17)} 上报清单核对</h3><p class="card-sub">${esc(profile.profile_key || c.profile_key || '')}</p></div>
						<span class="badge badge-purple">${required.length} 项</span>
					</div>
					<div class="check-list">${checkHtml}</div>
				</div>
				<div class="card start-card">
					<div class="section-kicker">${icon('sparkles', 13)} Start with DeepSeek</div>
					<h3 class="section-title">启动 DeepSeek 智能审查</h3>
					<p class="start-copy">DeepSeek Vision 将先逐份识别 ${docs.length} 份扫描件，再由审查规划、材料核验、一致性、制度合规、风险、报告与门禁智能体协同完成审查。所有智能决策均由 DeepSeek 完成，不提供本机离线降级。</p>
					<div class="model-chips">
						<span class="model-chip">推理 <code>${esc(models)}</code></span>
						<span class="model-chip">视觉 <code>${esc((state.config && state.config.vision_model) || 'deepseek-flash')}</code></span>
						<span class="model-chip">Function Calling</span>
					</div>
					<div class="chain-mini"><span>Vision</span><em>→</em><span>Planner</span><em>→</em><span>Material</span><em>→</em><span>Consistency</span><em>→</em><span>Policy · ReAct</span><em>→</em><span>Risk</span><em>→</em><span>Report</span><em>→</em><span>Gate</span><em>→</em><span>Deliver</span></div>
					<div class="start-actions">${startBtn}<span class="start-hint">识别 ${docs.length} 份材料 · 约 1.5–3 分钟</span></div>
				</div>
			</div>
		</div>`;
}

/* ============================================================
   Panel: overview
   ============================================================ */
function renderOverviewPanel() {
	if (!state.detail) {
		return `<div class="card">${emptyState('loader', '正在读取样本…', '正在加载受理档案与最近一次 DeepSeek 审查结果。')}</div>`;
	}
	const res = currentResult();
	const liveRun = activeForSelected();
	const live = isRunLive(liveRun);
	const caseId = state.selectedCaseId;
	const c = state.detail.case;
	if (res && res.report && res.report.opinion_markdown) {
		return renderResultOverview(res, liveRun, live);
	}
	if (live) {
		const docs = (c.docs || []).length;
		const banner = `<div class="card" style="margin-bottom:15px;display:flex;align-items:center;gap:12px;background:linear-gradient(135deg,#f4f9ff,#fff);border-color:#bfdbfe">
			<span class="spinner"></span>
			<div><b style="color:#1d4ed8">DeepSeek 正在审查 ${esc(caseId)}</b><div class="muted small">${esc(liveRun.message || '正在执行')} · 已用时 ${esc(elapsedSince(liveRun.started_at || liveRun.created_at))}</div></div>
			<span class="badge badge-blue" style="margin-left:auto">${esc(docs)} 份材料已进入受理</span>
		</div>`;
		return banner + renderDossier(caseId, c, liveRun);
	}
	const selectedRun = activeForSelected();
	if (selectedRun && selectedRun.status === 'failed' && !res) {
		const err = selectedRun.error || 'DeepSeek 调用失败，请稍后重试。';
		return `${emptyState('alert-triangle', '最近一次 DeepSeek 审查未完成', err)}
			${renderDossier(caseId, c, liveRun)}`;
	}
	if (res && res.status === 'failed') {
		const err = res.error || (state.detail.latest && state.detail.latest.error) || 'DeepSeek 审查失败，请稍后重试。';
		return `${emptyState('alert-triangle', '最近一次 DeepSeek 审查未完成', err)}
			${renderDossier(caseId, c, liveRun)}`;
	}
	return renderDossier(caseId, c, liveRun);
}

function renderResultOverview(res, liveRun, live) {
	const caseId = state.selectedCaseId;
	const so = res.stage_outputs || {};
	const report = res.report || so.report || {};
	const gate = res.gate || so.gate || {};
	const findings = collectFindings(res);
	const intake = so.intake || {};
	const material = so.material || {};
	const consistency = so.consistency || {};
	const policy = so.policy || {};
	const risk = so.risk || {};
	const reportObj = res.report || {};
	const conclusion = res.conclusion || reportObj.conclusion || '审查中';
	const summary = res.summary || reportObj.summary || '';
	const critical = findings.filter((f) => f.severity === 'critical').length;
	const major = findings.filter((f) => f.severity === 'major').length;
	const ev = evidenceRate(findings, res);
	const riskTags = Array.isArray(risk.risk_tags) ? risk.risk_tags : [];
	const clauseItems = [];
	const seenClauses = new Set();
	for (const f of findings) {
		if (f.clause_no && !seenClauses.has(f.clause_no)) {
			seenClauses.add(f.clause_no);
			clauseItems.push(f);
		}
	}
	const model = (res.models && res.models.reasoning) || (state.config && state.config.reasoning_model) || 'DeepSeek';
	const memory = state.detail ? state.detail.memory : null;
	const historyCount = memory && Array.isArray(memory.history) ? memory.history.length : 0;
	let memoryText;
	if (!intake.memory_loaded) memoryText = '本次消融组未启用客户级长期记忆（能力裁剪对照）。';
	else if (historyCount) memoryText = `已复用客户长期记忆：历史送审 <b>${historyCount}</b> 次；风险标签：${esc((memory.risk_tags || []).join('、') || '暂无')}；上次补件：${esc((memory.last_supplements || []).slice(0, 3).join('、') || '无')}。`;
	else memoryText = '首次送审，无历史记忆；本次结论与风险标签将在交付后写入客户级长期记忆。';
	const indicators = risk.indicators || {};
	const indicatorOrder = ['资产负债率', '利息保障倍数', '流动比率', '销售净利率', '测算额度上限万元'];
	const indicatorKeys = indicatorOrder.filter((k) => indicators[k] != null).concat(Object.keys(indicators).filter((k) => !indicatorOrder.includes(k)));
	const indicatorHtml = indicatorKeys.length
		? indicatorKeys.slice(0, 4).map((k) => `<div class="summary-mini-item"><span>${esc(k)}</span><b>${esc(formatIndicatorPlain(k, indicators[k]))}</b></div>`).join('')
		: '<span class="muted small">本组未获得财务指标（工具未启用）</span>';
	const scanDocs = (state.detail && state.detail.case && state.detail.case.docs)
		|| (res.case && res.case.docs) || [];
	const scanDocsHtml = scanDocs.length
		? scanDocs.map((d) => {
			const action = d.scan_available
				? `<button type="button" class="btn btn-soft btn-sm" data-scan-case="${attr(caseId)}" data-scan-file="${attr(d.file_id)}" data-scan-label="${attr(d.doc_type || '材料')}">${icon('eye', 13)} 查看</button>`
				: '<span class="badge badge-gray">未生成</span>';
			return `<div class="doc-scan-row"><div class="doc-scan-main"><span class="doc-name">${esc(d.doc_type || '材料')}</span><span class="doc-file">${esc(d.filename || '')}</span></div>${action}</div>`;
		}).join('')
		: '<span class="muted small">本次未包含材料。</span>';
	const tagsHtml = riskTags.length ? riskTags.map((t) => `<span class="tag-pill">${esc(t)}</span>`).join('') : '<span class="muted small">未触发规范风险标签</span>';
	const clausesHtml = clauseItems.length ? clauseItems.map((f) => `<span class="clause-chip" title="${attr(f.title || '')}"><code>${esc(f.clause_no)}</code><span>${esc(String(f.title || '').replace(/^条款命中：/, ''))}</span></span>`).join('') : '<span class="muted small">无命中制度条款</span>';
	const materialBadges = [];
	if ((material.missing || []).length) materialBadges.push(`<span class="badge badge-red">缺失 ${material.missing.length}</span>`);
	if ((material.expired || []).length) materialBadges.push(`<span class="badge badge-red">过期 ${material.expired.length}</span>`);
	if ((material.invalid || []).length) materialBadges.push(`<span class="badge badge-amber">不合规 ${material.invalid.length}</span>`);
	if ((material.quality_docs || []).length) materialBadges.push(`<span class="badge badge-amber">影像 ${material.quality_docs.length}</span>`);
	if ((consistency.conflicts || []).length) materialBadges.push(`<span class="badge badge-red">矛盾 ${consistency.conflicts.length}</span>`);
	const materialBadgeHtml = materialBadges.length ? materialBadges.join('') : '<span class="badge badge-success">未发现材料异常</span>';

	const gateNote = gate && gate.reason ? `<div class="gate-note">${icon('shield', 16)}<div><b>复核门禁：</b>${esc(gate.reason)}${gate.action ? ` <span class="badge ${gate.action === 'approve' ? 'badge-success' : gate.action === 'reject' ? 'badge-red' : 'badge-amber'}">${esc(gate.action)}</span>` : ''}</div></div>` : '';
	const runningNote = live ? `<div class="alert alert-info"><span class="spinner"></span><div><div class="alert-title">DeepSeek 仍在继续执行后续阶段</div><div>${esc(liveRun.message || '正在执行')}。下方为已生成内容，最终交付结果以门禁通过后的报告为准。</div></div></div>` : '';
	const reportReady = Boolean(reportObj.opinion_markdown);
	const actions = [];
	if (artifactAvailable('opinion')) actions.push(`<a class="btn btn-soft btn-sm" href="${artifactUrl(caseId, 'opinion')}" download>${icon('download', 14)} 下载意见书</a>`);
	if (artifactAvailable('zip')) actions.push(`<a class="btn btn-ghost btn-sm" href="${artifactUrl(caseId, 'zip')}" download>${icon('package', 14)} 上报包</a>`);
	const banner = conclusionBanner(conclusion, summary, CONCLUSION_CLASS[conclusion] || (live ? 'running' : 'running'), actions.join(''));
	const reportScrollHtml = reportReady
		? `<div class="report-scroll"><div class="markdown">${mdToHtml(reportObj.opinion_markdown)}</div></div>`
		: `<div class="report-scroll">${emptyState('file-text', '报告尚未生成', 'DeepSeek 正在汇总上游结果，报告完成后会显示在这里。')}</div>`;

	return `
		${banner}
		${gateNote}
		${runningNote}
		<div class="overview-grid">
			<div class="card report-card">
				<div class="report-toolbar">
					<div class="report-toolbar-title">${icon('file-text', 17)} 授信审查意见书 <span class="badge badge-gray">${esc(model)}</span></div>
					${artifactAvailable('opinion') ? `<a class="btn btn-soft btn-sm" href="${artifactUrl(caseId, 'opinion')}" download>${icon('download', 14)} 下载 Markdown</a>` : '<span class="badge badge-blue">审核中</span>'}
				</div>
				${reportScrollHtml}
			</div>
			<div class="stack">
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('sparkles', 17)} 审查摘要</h3><p class="card-sub">DeepSeek 多智能体结构化结果</p></div>${materialBadgeHtml}</div>
					<div class="summary-grid">
						<div class="summary-stat"><b>${findings.length}</b><span>审查结论</span></div>
						<div class="summary-stat critical"><b>${critical}</b><span>严重 critical</span></div>
						<div class="summary-stat major"><b>${major}</b><span>重要 major</span></div>
						<div class="summary-stat green"><b>${fmtPct(ev, 0)}</b><span>证据完整率</span></div>
					</div>
					<div class="summary-block"><div class="summary-block-title">${icon('alert-triangle', 14)} 风险标签</div><div class="tag-list">${tagsHtml}</div></div>
					<div class="summary-block"><div class="summary-block-title">${icon('scale', 14)} 命中条款</div><div class="tag-list">${clausesHtml}</div></div>
					<div class="summary-block"><div class="summary-block-title">${icon('user', 14)} 客户记忆</div><div class="summary-text">${memoryText}</div></div>
				</div>
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('trending-up', 17)} 财务指标</h3><p class="card-sub">Python 确定性计算，非模型心算</p></div><span class="badge badge-green">${esc(Object.keys(indicators).length)} 项</span></div>
					<div class="summary-mini-list">${indicatorHtml}</div>
				</div>
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('eye', 17)} 受理材料与扫描件</h3><p class="card-sub">DeepSeek Vision 识读的原始扫描件</p></div><span class="badge badge-gray">${scanDocs.length} 份</span></div>
					<div class="doc-scan-list">${scanDocsHtml}</div>
				</div>
			</div>
		</div>`;
}

/* ============================================================
   Panel: findings / policy / risk
   ============================================================ */
function renderFindingsPanel() {
	const res = currentResult();
	if (!res) {
		return emptyState('alert-triangle', '尚无审查结论', '启动一次 DeepSeek 审查后，这里会显示每条结论的证据链、条款依据与严重度。');
	}
	const findings = collectFindings(res);
	if (!findings.length) {
		if (isRunLive(activeForSelected())) return emptyState('loader', 'DeepSeek 正在形成审查结论', '材料、一致性、制度与风险智能体完成后，问题与证据会汇集到这里。');
		return emptyState('shield', '未发现需补正的问题', '本次审查没有识别到材料缺失、口径矛盾、条款违规或风险信号。');
	}
	const counts = {
		all: findings.length,
		critical: findings.filter((f) => f.severity === 'critical').length,
		major: findings.filter((f) => f.severity === 'major').length,
		minor: findings.filter((f) => f.severity === 'minor' || f.severity === 'info').length
	};
	const filters = [
		['all', '全部'], ['critical', '严重'], ['major', '重要'], ['minor', '提示/信息']
	];
	const active = state.findingsFilter || 'all';
	const filtered = findings.filter((f) => {
		if (active === 'all') return true;
		if (active === 'minor') return f.severity === 'minor' || f.severity === 'info';
		return f.severity === active;
	});
	const filterHtml = filters.map(([id, label]) => `<button type="button" class="filter-chip ${active === id ? 'active' : ''}" data-filter="${id}">${label}<span class="filter-count">${counts[id]}</span></button>`).join('');
	const cards = filtered.length ? filtered.map(findingCard).join('') : emptyState('check-circle', '该筛选下暂无结论', '可以切换其它严重度查看全部审查发现。');
	return `
		<div class="filter-row">${filterHtml}</div>
		<div class="findings-list">${cards}</div>`;
}

function parseTraceLine(line) {
	const s = String(line || '');
	if (s.startsWith('thought：') || s.startsWith('thought:')) return { kind: 'thought', label: '思考', text: s.replace(/^thought[：:]\s*/, '') };
	if (s.startsWith('act：') || s.startsWith('act:')) return { kind: 'act', label: '行动', text: s.replace(/^act[：:]\s*/, '') };
	if (s.startsWith('observe：') || s.startsWith('observe:')) return { kind: 'observe', label: '观察', text: s.replace(/^observe[：:]\s*/, '') };
	return { kind: 'thought', label: '轨迹', text: s };
}

function renderTraceList(trace) {
	if (!Array.isArray(trace) || !trace.length) {
		return emptyState('search', '暂无 ReAct 轨迹', '该消融组未启用工具检索，或尚未执行到制度检索阶段。');
	}
	return `<div class="trace-list">${trace.map((line) => {
		const t = parseTraceLine(line);
		return `<div class="trace-item ${t.kind}"><span class="trace-kind ${t.kind}">${t.label}</span><span class="trace-text">${esc(t.text)}</span></div>`;
	}).join('')}</div>`;
}

function renderPolicyPanel() {
	const res = currentResult();
	if (!res) return emptyState('scale', '尚未进行制度检索', '启动 DeepSeek 审查后，制度合规智能体会通过 Function Calling 检索条款并留下 ReAct 轨迹。');
	const so = res.stage_outputs || {};
	const policy = so.policy || {};
	const retrieved = Array.isArray(policy.retrieved) ? policy.retrieved : [];
	const policyFindings = Array.isArray(policy.findings) ? policy.findings : [];
	const trace = Array.isArray(policy.react_trace) ? policy.react_trace : (Array.isArray(res.react_trace) ? res.react_trace : []);
	const clauseMap = new Map();
	for (const f of policyFindings) {
		if (f.clause_no && f.clause_quote) {
			clauseMap.set(f.clause_no, f);
		}
	}
	const usedHtml = clauseMap.size
		? Array.from(clauseMap.values()).map((f) => `<div class="clause-used"><div class="clause-used-head"><code>${esc(f.clause_no)}</code>${severityBadge(f.severity)}</div><h3>${esc(String(f.title || '').replace(/^条款命中：/, ''))}</h3><div class="quote">${esc(f.clause_quote)}</div></div>`).join('')
		: '<span class="muted small">本次未命中需要列示的制度条款</span>';
	const retrievedHtml = retrieved.length
		? retrieved.map((h) => `<div class="retrieved-item"><span class="retrieved-score">${Number(h.keyword_score || 0).toFixed(0)}</span><div class="retrieved-main"><div class="retrieved-title"><code>${esc(h.clause_no)}</code>${esc(h.title || '')}</div><div class="retrieved-quote">${esc(h.quote || '')}</div></div></div>`).join('')
		: '<span class="muted small">没有候选条款（工具未启用或尚未检索）</span>';
	return `
		<div class="stat-strip">
			<span class="stat-mini">${icon('search', 14)} 候选条款 <b>${retrieved.length}</b></span>
			<span class="stat-mini">${icon('scale', 14)} 命中条款 <b>${clauseMap.size}</b></span>
			<span class="stat-mini">${icon('terminal', 14)} ReAct 步骤 <b>${trace.length}</b></span>
		</div>
		<div class="policy-grid">
			<div class="card">
				<div class="card-head"><div><h3 class="card-title">${icon('terminal', 17)} ReAct 检索轨迹</h3><p class="card-sub">DeepSeek 通过 Function Calling 自主检索与核对条款</p></div><span class="badge badge-purple">Policy · ReAct</span></div>
				${renderTraceList(trace)}
			</div>
			<div class="stack">
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('scale', 17)} 已命中条款</h3><p class="card-sub">条款原文由程序与制度库逐字校验</p></div></div>
					<div class="clause-used-list">${usedHtml}</div>
				</div>
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('search', 17)} 候选条款</h3><p class="card-sub">search_policy 返回并去重</p></div><span class="badge badge-gray">${retrieved.length} 条</span></div>
					<div class="retrieved-list">${retrievedHtml}</div>
				</div>
			</div>
		</div>`;
}

function formatIndicatorPlain(name, value) {
	const n = Number(value);
	if (name === '资产负债率' || name === '销售净利率') return `${(n * 100).toFixed(2)}%`;
	if (name === '测算额度上限万元') return `${fmtInt(n)} 万元`;
	return Number.isFinite(n) ? n.toFixed(2).replace(/\.00$/, '') : '—';
}

function indicatorCard(name, value, audit, applyAmount) {
	const n = Number(value);
	let kind = 'num', max = Math.max(1, Math.abs(n) || 1), threshold = null, thresholdLabel = '参考阈值', riskDir = 'high', unit = '';
	if (name === '资产负债率') { kind = 'pct'; max = 1; threshold = Number(audit.debt_ratio_limit); thresholdLabel = '审慎阈值'; riskDir = 'high'; unit = '%'; }
	else if (name === '销售净利率') { kind = 'pct'; max = 0.4; unit = '%'; }
	else if (name === '利息保障倍数') { kind = 'num'; max = 6; threshold = Number(audit.interest_coverage_min); thresholdLabel = '参考下限'; riskDir = 'low'; }
	else if (name === '流动比率') { kind = 'num'; max = 3; threshold = Number(audit.current_ratio_min); thresholdLabel = '参考下限'; riskDir = 'low'; }
	else if (name === '测算额度上限万元') { kind = 'wan'; max = Math.max(n, Number(applyAmount) || 0) * 1.15 || 1; threshold = applyAmount; thresholdLabel = '本次申请'; riskDir = 'high'; unit = ' 万元'; }
	const isPct = kind === 'pct';
	const valueText = isPct ? fmtPct(n, 2) : kind === 'wan' ? `${fmtInt(n)} 万元` : (Number.isFinite(n) ? n.toFixed(2).replace(/\.00$/, '') : '—');
	let stateCls = 'blue';
	let fillCls = '';
	if (threshold != null && Number.isFinite(threshold)) {
		const danger = riskDir === 'high' ? n > threshold : n < threshold;
		stateCls = danger ? 'danger' : 'safe';
		fillCls = danger ? 'danger' : 'safe';
	}
	const displayPct = Math.max(0, Math.min(100, (n / max) * 100));
	let thresholdText = '';
	let markerHtml = '';
	if (threshold != null && Number.isFinite(threshold)) {
		const tPct = Math.max(0, Math.min(100, (threshold / max) * 100));
		const thresholdDisplay = isPct ? fmtPct(threshold, 0) : kind === 'wan' ? `${fmtInt(threshold)} 万元` : String(threshold);
		const direction = riskDir === 'high' ? '≤' : '≥';
		thresholdText = `<div class="indicator-threshold">${esc(thresholdLabel)}：${direction} ${esc(thresholdDisplay)}</div>`;
		markerHtml = `<span class="indicator-marker" style="left:${tPct}%" title="${attr(thresholdLabel)}"></span>`;
	}
	return `
		<div class="indicator-card">
			<div class="indicator-top"><span class="indicator-name">${esc(name)}</span><span class="indicator-value ${stateCls}">${esc(valueText)}</span></div>
			<div class="indicator-meta">${isPct ? '比率指标' : kind === 'wan' ? 'Python 测算结果' : '倍数 / 比率指标'}</div>
			${kind === 'wan' ? '' : `<div class="indicator-bar"><div class="indicator-fill ${fillCls}" style="width:${displayPct}%"></div>${markerHtml}</div>`}
			${thresholdText}
		</div>`;
}

function renderRiskPanel() {
	const res = currentResult();
	if (!res) return emptyState('trending-up', '尚未进行财务风险分析', 'DeepSeek 风险分析智能体会调用 Python 工具计算指标并识别风险信号。');
	const so = res.stage_outputs || {};
	const risk = so.risk || {};
	const indicators = risk.indicators || {};
	const audit = (state.config && state.config.audit) || {};
	const applyAmount = res.case && res.case.apply_amount_wan ? res.case.apply_amount_wan : (state.detail && state.detail.case ? state.detail.case.apply_amount_wan : 0);
	const indicatorOrder = ['资产负债率', '利息保障倍数', '流动比率', '销售净利率', '测算额度上限万元'];
	const keys = indicatorOrder.filter((k) => indicators[k] != null).concat(Object.keys(indicators).filter((k) => !indicatorOrder.includes(k)));
	const indicatorHtml = keys.length ? keys.map((k) => indicatorCard(k, indicators[k], audit, applyAmount)).join('') : '';
	const riskTags = Array.isArray(risk.risk_tags) ? risk.risk_tags : [];
	const tagsHtml = riskTags.length ? riskTags.map((t) => `<span class="risk-tag">${icon('alert-triangle', 13)} ${esc(t)}</span>`).join('') : '<span class="badge badge-success">未触发规范风险标签</span>';
	const riskFindings = (Array.isArray(risk.findings) ? risk.findings : []);
	const findingsHtml = riskFindings.length ? riskFindings.map(findingCard).join('') : emptyState('shield', '风险智能体未提出额外风险信号', '财务指标与担保/集中度等事实均在审慎阈值范围内，或本消融组未启用相应工具。');
	const thresholdRows = [
		['影像置信度阈值', audit.confidence_threshold != null ? `${Math.round(audit.confidence_threshold * 100)}%` : '—'],
		['资产负债率审慎阈值', audit.debt_ratio_limit != null ? fmtPct(audit.debt_ratio_limit, 0) : '—'],
		['利息保障倍数下限', audit.interest_coverage_min != null ? String(audit.interest_coverage_min) : '—'],
		['流动比率参考下限', audit.current_ratio_min != null ? String(audit.current_ratio_min) : '—'],
		['要求证据链', audit.require_evidence ? '是' : '否'],
		['critical 阻塞门禁', audit.block_on_critical ? '是' : '否']
	].map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('');
	return `
		<div class="stat-strip">
			<span class="stat-mini">${icon('trending-up', 14)} 财务指标 <b>${keys.length}</b></span>
			<span class="stat-mini">${icon('alert-triangle', 14)} 风险标签 <b>${riskTags.length}</b></span>
			<span class="stat-mini">${icon('cpu', 14)} 计算方式 <b>Python 工具</b></span>
		</div>
		<div class="policy-grid">
			<div class="stack">
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('trending-up', 17)} 财务指标</h3><p class="card-sub">仅展示 calc_financial_indicators 工具返回值</p></div></div>
					${indicatorHtml ? `<div class="indicator-grid">${indicatorHtml}</div>` : emptyState('cpu', '本组未获得财务指标', '基础对照组未启用工具；完整系统会通过 DeepSeek Function Calling 调用 Python 计算指标。')}
				</div>
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('alert-triangle', 17)} 风险信号与结论</h3><p class="card-sub">规范标签与结构化 findings</p></div></div>
					<div class="risk-tag-list" style="margin-bottom:12px">${tagsHtml}</div>
					<div class="findings-list">${findingsHtml}</div>
				</div>
			</div>
			<div class="stack">
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('shield', 17)} 审查阈值与开关</h3><p class="card-sub">来自 config.yaml · audit</p></div></div>
					<table class="threshold-table">${thresholdRows}</table>
				</div>
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('scale', 17)} 风险标签口径</h3><p class="card-sub">风险智能体必须遵循规范标签</p></div></div>
					<div class="summary-text">保证人逾期 · 担保能力不足 · 客户集中度超限 · 资产负债率过高 · 利息保障倍数不足。<br><br>风险发现由 DeepSeek 生成，但金额、比率、阈值与条款原文由工具或制度库提供，模型不得心算或编造。</div>
				</div>
			</div>
		</div>`;
}

/* ============================================================
   Panel: workflow / deliver / evaluation
   ============================================================ */
function renderWorkflowPanel() {
	const res = currentResult();
	const liveRun = activeForSelected();
	if (!res && !liveRun) return emptyState('cpu', '尚未产生工作流记录', '启动一次 DeepSeek 审查后，这里会展示每个阶段的耗时、模型调用与工具轨迹。');
	const timeline = (liveRun && liveRun.timeline && liveRun.timeline.length ? liveRun.timeline : (res && res.timeline) || []);
	const usage = (res && res.usage) || {};
	const llmCalls = (res && Array.isArray(res.llm_calls)) ? res.llm_calls : [];
	const toolLog = (res && Array.isArray(res.tool_log)) ? res.tool_log : [];
	const retryRecords = (res && Array.isArray(res.retry_records) && res.retry_records.length ? res.retry_records : (liveRun && liveRun.retry_records) || []);
	const events = (liveRun && Array.isArray(liveRun.events)) ? liveRun.events : [];
	const groups = {};
	for (const call of llmCalls) {
		const key = `${call.model || 'DeepSeek'} · ${call.operation || 'call'}`;
		if (!groups[key]) groups[key] = { calls: 0, prompt: 0, completion: 0, total: 0 };
		groups[key].calls += 1;
		groups[key].prompt += Number(call.prompt_tokens) || 0;
		groups[key].completion += Number(call.completion_tokens) || 0;
		groups[key].total += Number(call.total_tokens) || 0;
	}
	const groupRows = Object.entries(groups).map(([key, g]) => `<tr><td class="mono">${esc(key)}</td><td class="num">${g.calls}</td><td class="num">${fmtInt(g.prompt)}</td><td class="num">${fmtInt(g.completion)}</td><td class="num">${fmtInt(g.total)}</td></tr>`).join('');
	const timelineRows = timeline.map((r) => {
		const success = r.success !== false;
		const status = success ? '<span class="badge badge-success">完成</span>' : '<span class="badge badge-red">失败</span>';
		const label = (stageMetaMap()[r.stage] && stageMetaMap()[r.stage].label) || r.name || r.stage;
		return `<tr><td>${esc(label)}</td><td class="num">${esc(fmtClock(r.started_at) || '—')}</td><td class="num">${esc(fmtDuration(r.time || 0))}</td><td>${status}</td><td class="num">${esc(r.retries != null ? r.retries : 0)}</td></tr>`;
	}).join('');
	const retryHtml = retryRecords.length
		? `<div class="retry-box"><b>门禁退回记录：</b>${retryRecords.map((r) => `<div>${esc(stageLabel(r.from_stage || 'gate'))} → ${esc(stageLabel(r.to_stage || 'report'))}${r.retry_count ? `（第 ${r.retry_count} 次）` : ''}：${esc(r.reason || '')}</div>`).join('')}</div>`
		: '';
	const toolsHtml = toolLog.length ? `<div class="log-list">${toolLog.map((t) => `<details class="log-item"><summary><span class="log-tool">${esc(t.tool || '')}</span><span class="log-args">${esc(JSON.stringify(t.args || {}))}</span></summary><div class="log-body"><pre>${esc(String(t.result_preview || ''))}</pre></div></details>`).join('')}</div>` : emptyState('terminal', '暂无工具调用记录', 'ReAct 工具与控制工具调用将在这里留下轨迹。');
	const eventsHtml = events.length ? `<div class="event-console">${events.map((e) => {
		const cls = e.type === 'stage_error' || e.type === 'workflow_complete' && e.state === 'failed' ? 'error' : (e.type === 'workflow_complete' || e.type === 'stage_complete' ? 'done' : '');
		const typeLabel = EVIDENCE_TYPES[e.type] || e.type || '事件';
		const msg = e.message || e.summary || e.reason || '';
		return `<div class="event-line"><span class="event-ts">${esc(fmtClock(e.ts))}</span><span class="event-type ${cls}">[${esc(typeLabel)}]</span><span>${esc(msg)}</span></div>`;
	}).join('')}</div>` : emptyState('cpu', '暂无实时事件流', '历史任务未缓存事件流；发起新的 DeepSeek 审查可实时观察。');
	return `
		${retryHtml}
		<div class="panel-grid">
			<div class="card">
				<div class="card-head"><div><h3 class="card-title">${icon('clock', 17)} 阶段时间线</h3><p class="card-sub">按实际执行顺序记录，包含退回重做</p></div><span class="badge badge-gray">${timeline.length} 次执行</span></div>
				${timeline.length ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>阶段</th><th>开始</th><th>耗时</th><th>状态</th><th>重试</th></tr></thead><tbody>${timelineRows}</tbody></table></div>` : emptyState('clock', '尚无阶段记录', '等待 DeepSeek 审查开始。')}
			</div>
			<div class="card">
				<div class="card-head"><div><h3 class="card-title">${icon('cpu', 17)} 模型调用与 Token</h3><p class="card-sub">按模型 / 调用方式统计</p></div><span class="badge badge-blue">DeepSeek</span></div>
				<div class="usage-grid">
					<div class="usage-card"><b>${fmtInt(usage.calls || 0)}</b><span>模型调用</span></div>
					<div class="usage-card"><b>${fmtInt(usage.prompt_tokens || 0)}</b><span>输入 Token</span></div>
					<div class="usage-card"><b>${fmtInt(usage.completion_tokens || 0)}</b><span>输出 Token</span></div>
					<div class="usage-card"><b>${fmtInt(usage.total_tokens || 0)}</b><span>合计 Token</span></div>
				</div>
				${groupRows ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>模型 / 方式</th><th>次数</th><th>输入</th><th>输出</th><th>合计</th></tr></thead><tbody>${groupRows}</tbody></table></div>` : '<div class="muted small">暂无模型用量明细（需要一次新的 DeepSeek 运行）。</div>'}
			</div>
		</div>
		<div class="panel-grid" style="margin-top:15px">
			<div class="card">
				<div class="card-head"><div><h3 class="card-title">${icon('terminal', 17)} 工具调用轨迹</h3><p class="card-sub">Function Calling / 编排器调用记录</p></div><span class="badge badge-gray">${toolLog.length} 次</span></div>
				${toolsHtml}
			</div>
			<div class="card">
				<div class="card-head"><div><h3 class="card-title">${icon('cpu', 17)} 实时事件流</h3><p class="card-sub">DeepSeek 工作流事件</p></div><span class="badge badge-gray">${events.length} 条</span></div>
				${eventsHtml}
			</div>
		</div>`;
}

function renderDeliverPanel() {
	const res = currentResult();
	if (!res) return emptyState('package', '尚未产生交付产物', '完成 DeepSeek 审查与门禁复核后，意见书、补正清单、台账与上报包会生成在这里。');
	const caseId = state.selectedCaseId;
	const delivery = res.delivery || {};
	const validation = delivery.validation || {};
	const validationItems = Object.entries(validation);
	const okCount = validationItems.filter(([, v]) => v).length;
	const artifactDefs = [
		{ key: 'opinion', icon: 'file-text', title: '授信审查意见书', sub: 'Markdown · 含证据链、财务指标、制度依据与 ReAct 轨迹' },
		{ key: 'checklist', icon: 'clipboard', title: '材料补正清单', sub: 'Markdown · 按严重度列出补正与人工核对事项' },
		{ key: 'zip', icon: 'package', title: '上报材料包', sub: 'ZIP · 意见书、补正清单与按规范命名的材料' },
		{ key: 'result', icon: 'database', title: '结构化审查结果', sub: 'JSON · 结论、补正清单与台账行' },
		{ key: 'summary', icon: 'cpu', title: '工作流摘要', sub: 'JSON · 阶段耗时、Token 用量与工具调用记录' }
	];
	const artifactHtml = artifactDefs.map((a) => {
		const exists = artifactAvailable(a.key);
		const link = exists
			? `<a class="artifact-link" href="${artifactUrl(caseId, a.key)}" download>${icon('download', 14)} 下载文件</a>`
			: `<span class="artifact-link disabled">${icon('lock', 14)} 待门禁交付</span>`;
		return `<div class="artifact-card"><span class="artifact-icon">${icon(a.icon, 18)}</span><div class="artifact-main"><div class="artifact-title">${esc(a.title)}</div><div class="artifact-sub">${esc(a.sub)}</div>${link}</div></div>`;
	}).join('');
	const validationHtml = validationItems.length
		? `<div class="validation-list">${validationItems.map(([name, ok]) => `<div class="validation-item ${ok ? '' : 'bad'}">${icon(ok ? 'check-circle' : 'x-circle', 15)}<span>${esc(name)}</span></div>`).join('')}</div>`
		: emptyState('shield', '交付校验尚未执行', '报告通过复核门禁后，交付阶段会执行 8 项落盘校验。');
	const rate = res.delivery && res.delivery.evidence_rate ? String(res.delivery.evidence_rate) : null;
	return `
		<div class="panel-grid">
			<div class="card">
				<div class="card-head"><div><h3 class="card-title">${icon('package', 17)} 交付产物</h3><p class="card-sub">${esc(delivery.summary || '完成审查后自动生成并校验产物')}</p></div><span class="badge ${validationItems.length && okCount === validationItems.length ? 'badge-success' : 'badge-gray'}">${validationItems.length ? `${okCount}/${validationItems.length} 校验通过` : '待交付'}</span></div>
				<div class="artifact-grid">${artifactHtml}</div>
			</div>
			<div class="stack">
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('shield', 17)} 产物校验</h3><p class="card-sub">生成 ≠ 完成：程序逐项验证产物完整与命名合规</p></div></div>
					${validationHtml}
				</div>
				<div class="card">
					<div class="card-head"><div><h3 class="card-title">${icon('check-circle', 17)} 证据完整率</h3><p class="card-sub">由交付阶段程序化抽取</p></div></div>
					<div class="big-rate"><b>${rate ? esc((Number(rate) * 100).toFixed(0)) : '—'}<span style="font-size:18px">%</span></b><span>${rate ? `${rate} · 所有 findings 证据链覆盖` : '尚未交付'}</span></div>
					<div class="divider"></div>
					<div class="summary-text">${res.delivery && res.delivery.files ? `交付位置：<code>${esc((res.workflow_dir || '').replace(/\\/g, '/'))}</code> 与 <code>output/${esc(caseId)}/</code>。` : '交付后可在本页下载意见书、补正清单、上报包和工作流摘要。'}</div>
				</div>
			</div>
		</div>`;
}

function renderEvaluationPanel() {
	const ev = state.evaluations;
	if (!ev || !ev.report) {
		if (state.evalLoading) return `<div class="card">${emptyState('bar-chart', '正在汇总评测…', '正在读取 DeepSeek 运行记录并计算消融指标。')}</div>`;
		return `<div class="eval-head"><div><div class="section-kicker">${icon('bar-chart', 13)} Evaluation</div><h2 class="section-title">DeepSeek 评测看板</h2><p class="section-desc">基于 gold 标注对字段召回、证据链与结论准确率进行对比。</p></div><button type="button" class="btn btn-ghost btn-sm" data-action="refresh-eval">${icon('refresh', 14)} 刷新评测</button></div>${emptyState('bar-chart', '暂无评测数据', '完成至少一次 DeepSeek 审查后，点击“刷新评测”生成报告。')}`;
	}
	const report = ev.report;
	const groups = report.ablation_summary || {};
	const groupKeys = Object.keys(groups).sort();
	const cases = Array.isArray(report.cases) ? report.cases : [];
	const totalRuns = cases.length;
	const bestConclusion = groupKeys.length ? Math.max(...groupKeys.map((k) => Number(groups[k]['结论准确率']) || 0)) : 0;
	const weightedEvidence = totalRuns ? cases.reduce((sum, r) => sum + (Number(r['证据完整率']) || 0), 0) / totalRuns : 0;
	const summaryHtml = `
		<div class="eval-summary">
			<div class="eval-summary-card"><b>${totalRuns}</b><span>DeepSeek 运行样本</span></div>
			<div class="eval-summary-card"><b>${groupKeys.length}</b><span>消融组</span></div>
			<div class="eval-summary-card"><b>${fmtPct(bestConclusion, 0)}</b><span>最高结论准确率</span></div>
			<div class="eval-summary-card"><b>${fmtPct(weightedEvidence, 0)}</b><span>平均证据完整率</span></div>
		</div>`;
	const metricDefs = [
		['结论准确率', '结论准确率', '1'],
		['条款引用_recall', '条款召回', ''],
		['证据完整率', '证据完整率', 'alt'],
		['矛盾对_recall', '矛盾召回', ''],
		['风险_recall', '风险召回', 'alt']
	];
	const groupsHtml = groupKeys.length
		? `<div class="eval-groups">${groupKeys.map((ab) => {
			const g = groups[ab] || {};
			const bars = metricDefs.map(([key, label, alt]) => {
				const v = Math.max(0, Math.min(1, Number(g[key]) || 0));
				return `<div class="bar-row"><span class="bar-label">${esc(label)}</span><span class="bar-track"><span class="bar-fill ${alt}" style="width:${(v * 100).toFixed(1)}%"></span></span><span class="bar-value">${Math.round(v * 100)}%</span></div>`;
			}).join('');
			return `<div class="eval-group"><div class="eval-group-head"><div class="eval-group-name"><span class="eval-letter">${esc(ab)}</span>${esc(GROUP_NAMES[ab] || ab)}</div><span class="eval-group-meta">${esc(g['样本数'] || 0)} 个样本 · 平均 ${fmtDuration(g['平均耗时秒'] || 0)}</span></div>${bars}</div>`;
		}).join('')}</div>`
		: emptyState('bar-chart', '暂无分组指标', '运行 DeepSeek 审查后自动生成。');
	const caseRows = cases.sort((a, b) => String(a.ablation).localeCompare(String(b.ablation)) || String(a.case_id).localeCompare(String(b.case_id))).map((r) => {
		const ok = Boolean(r['结论正确']);
		const clauses = Array.isArray(r['命中条款']) ? r['命中条款'] : [];
		const tags = Array.isArray(r['风险标签']) ? r['风险标签'] : [];
		return `<tr><td><span class="case-code" style="color:#1d4ed8">${esc(r.case_id)}</span></td><td><span class="badge badge-blue">${esc(r.ablation)}</span></td><td>${ok ? `<span class="badge badge-success">${icon('check', 11)} ${esc(r['预测结论'] || '')}</span>` : `<span class="badge badge-red">${icon('x', 11)} ${esc(r['预测结论'] || '')}</span>`}</td><td>${esc(r['期望结论'] || '')}</td><td class="num">${fmtPct(r['证据完整率'], 0)}</td><td class="mono">${esc(clauses.join('、') || '—')}</td><td class="mono">${esc(tags.join('、') || '—')}</td><td class="num">${esc(fmtDuration(r['耗时秒'] || 0))}</td></tr>`;
	}).join('');
	return `
		<div class="eval-head">
			<div><div class="section-kicker">${icon('bar-chart', 13)} Evaluation</div><h2 class="section-title">DeepSeek 评测看板</h2><p class="section-desc">基于 gold 标注评估字段召回、条款引用、证据链与结论准确率。生成于 ${esc(fmtDate(report.generated_at))}。</p></div>
			<button type="button" class="btn btn-ghost btn-sm" data-action="refresh-eval" ${state.evalLoading ? 'disabled' : ''}>${icon(state.evalLoading ? 'loader' : 'refresh', 14, state.evalLoading ? 'spin' : '')} ${state.evalLoading ? '刷新中…' : '刷新评测'}</button>
		</div>
		${summaryHtml}
		${groupsHtml}
		<div class="card" style="padding:0;overflow:hidden;margin-top:15px">
			<div class="card-head mb-0" style="padding:17px 19px 11px"><div><h3 class="card-title">${icon('database', 17)} 逐样本明细</h3><p class="card-sub">仅统计 engine=deepseek 的工作流运行；gold 为教学合成标注</p></div><span class="badge badge-gray">${totalRuns} 条</span></div>
			${cases.length ? `<div class="table-wrap" style="border:0;border-radius:0"><table class="data-table"><thead><tr><th>样本</th><th>组</th><th>预测结论</th><th>期望结论</th><th>证据完整率</th><th>命中条款</th><th>风险标签</th><th>耗时</th></tr></thead><tbody>${caseRows}</tbody></table></div>` : emptyState('database', '暂无逐样本明细', '完成 DeepSeek 审查后重新刷新评测。')}
		</div>
		<div class="eval-note">指标口径：缺失项 / 矛盾对 / 条款引用 / 风险标签精确率与召回率，与 gold 标注集合比较。消融组 A/B/C/D 只裁剪工具、一致性、门禁与长期记忆能力，所有启用的智能角色仍然调用 DeepSeek。评测报告落盘于 <code>evaluations/evaluation_report.md</code>。</div>`;
}

/* ============================================================
   Markdown renderer (safe, dependency-free)
   ============================================================ */
function inlineMd(text) {
	return esc(text)
		.replace(/`([^`]+)`/g, '<code>$1</code>')
		.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
		.replace(/(^|\s)\*([^*\s][^*]*)\*/g, '$1<em>$2</em>');
}
function splitTableRow(line) {
	return String(line).trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());
}
function isTableSeparator(line) {
	return /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$/.test(String(line));
}
function mdToHtml(md) {
	const lines = String(md || '').replace(/\r\n?/g, '\n').split('\n');
	const out = [];
	let i = 0;
	const paragraphStops = (line) => /^(#{1,6})\s+/.test(line) || /^\s*>/.test(line) || /^\s*```/.test(line) || /^\s*([-*+]|\d+\.)\s+/.test(line) || /^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line);
	while (i < lines.length) {
		const line = lines[i];
		if (!line.trim()) { i += 1; continue; }
		const h = line.match(/^(#{1,6})\s+(.*)$/);
		if (h) {
			const lvl = h[1].length;
			out.push(`<h${lvl}>${inlineMd(h[2])}</h${lvl}>`);
			i += 1; continue;
		}
		if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) { out.push('<hr>'); i += 1; continue; }
		if (/^\s*>/.test(line)) {
			const buf = [];
			while (i < lines.length && /^\s*>/.test(lines[i])) {
				buf.push(lines[i].replace(/^\s*>\s?/, ''));
				i += 1;
			}
			out.push(`<blockquote>${buf.map(inlineMd).join('<br>')}</blockquote>`);
			continue;
		}
		if (/^\s*```/.test(line)) {
			const buf = [];
			i += 1;
			while (i < lines.length && !/^\s*```/.test(lines[i])) { buf.push(lines[i]); i += 1; }
			if (i < lines.length) i += 1;
			out.push(`<pre><code>${esc(buf.join('\n'))}</code></pre>`);
			continue;
		}
		if (line.includes('|') && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
			const header = splitTableRow(line);
			i += 2;
			const rows = [];
			while (i < lines.length && lines[i].includes('|') && lines[i].trim()) {
				if (isTableSeparator(lines[i])) { i += 1; continue; }
				rows.push(splitTableRow(lines[i]));
				i += 1;
			}
			out.push(`<table><thead><tr>${header.map((c) => `<th>${inlineMd(c)}</th>`).join('')}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((c) => `<td>${inlineMd(c)}</td>`).join('')}</tr>`).join('')}</tbody></table>`);
			continue;
		}
		if (/^\s*([-*+]|\d+\.)\s+/.test(line)) {
			const ordered = /^\s*\d+\./.test(line);
			const items = [];
			while (i < lines.length && /^\s*([-*+]|\d+\.)\s+/.test(lines[i])) {
				let text = lines[i].replace(/^\s*([-*+]|\d+\.)\s+/, '');
				i += 1;
				while (i < lines.length && /^\s{2,}\S/.test(lines[i]) && !paragraphStops(lines[i])) {
					text += ' ' + lines[i].trim();
					i += 1;
				}
				items.push(`<li>${inlineMd(text)}</li>`);
			}
			out.push(ordered ? `<ol>${items.join('')}</ol>` : `<ul>${items.join('')}</ul>`);
			continue;
		}
		const buf = [line];
		i += 1;
		while (i < lines.length && lines[i].trim() && !paragraphStops(lines[i]) && !(lines[i].includes('|') && i + 1 < lines.length && isTableSeparator(lines[i + 1]))) {
			buf.push(lines[i]);
			i += 1;
		}
		out.push(`<p>${buf.map(inlineMd).join('<br>')}</p>`);
	}
	return out.join('\n');
}

/* ============================================================
   Modal
   ============================================================ */
function renderModal() {
	const root = document.getElementById('modalRoot');
	if (!root) return;
	if (!state.modal) {
		root.innerHTML = '';
		document.body.style.overflow = '';
		return;
	}
	const { caseId, fileId, label } = state.modal;
	document.body.style.overflow = 'hidden';
	root.innerHTML = `
		<div class="modal-backdrop" data-close-modal="backdrop">
			<div class="modal" role="dialog" aria-modal="true" aria-label="扫描件预览">
				<div class="modal-head"><div class="modal-title">${icon('eye', 16)} ${esc(caseId)} · ${esc(label || fileId)} · DeepSeek Vision 输入扫描件</div><button type="button" class="modal-close" data-close-modal="button" aria-label="关闭">${icon('x', 16)}</button></div>
				<div class="modal-body"><img class="scan-image" src="/api/cases/${encodeURIComponent(caseId)}/scans/${encodeURIComponent(fileId)}" alt="${attr(caseId)} ${attr(label || fileId)} 扫描件"></div>
			</div>
		</div>`;
}

/* ============================================================
   Data loading / actions
   ============================================================ */
async function refreshOverview() {
	const data = await api('/api/overview');
	state.overview = data;
	state.cases = data.cases || [];
	state.config = data.config || {};
	state.activeRuns = data.active_runs || [];
	state.loading = false;
}

async function loadEvaluations() {
	if (state.evalLoading) return;
	state.evalLoading = true;
	try {
		state.evaluations = await api('/api/evaluations');
	} catch (e) {
		toast(`评测数据加载失败：${e.message}`, 'error');
	} finally {
		state.evalLoading = false;
	}
}

async function selectCase(caseId, options = {}) {
	if (!caseId) return;
	state.selectedCaseId = caseId;
	state.activeTab = 'overview';
	state.findingsFilter = 'all';
	state.lastPanelHtml = null;
	state.lastPanelTab = null;
	state.detail = null;
	if (state.activeRun && state.activeRun.case_id !== caseId && !isRunLive(state.activeRun)) {
		state.activeRun = null;
	}
	if (options.pushHash !== false) history.replaceState(null, '', `#${caseId}`);
	render();
	scrollActiveCaseIntoView();
	try {
		const detail = await api(`/api/cases/${encodeURIComponent(caseId)}`);
		if (state.selectedCaseId !== caseId) return;
		state.detail = detail;
		if (detail.latest && state.activeRun && state.activeRun.case_id === caseId && !isRunLive(state.activeRun)) {
			state.activeRun = null;
		}
		render();
		if (detail.active_run_id && !isRunLive(state.activeRun)) {
			await attachRun(detail.active_run_id);
		}
	} catch (e) {
		if (state.selectedCaseId === caseId) {
			state.detail = null;
			toast(`样本详情加载失败：${e.message}`, 'error');
			render();
		}
	}
}

function updateActiveRunsFromRun(run) {
	const list = state.activeRuns || [];
	const idx = list.findIndex((r) => r.run_id === run.run_id);
	if (isRunLive(run)) {
		const entry = { run_id: run.run_id, case_id: run.case_id, status: run.status, message: run.message };
		if (idx >= 0) list[idx] = entry; else list.push(entry);
	} else if (idx >= 0) {
		list.splice(idx, 1);
	}
	state.activeRuns = list;
}

async function pollRun(runId) {
	if (state.pollingRunId !== runId) return;
	try {
		const run = await api(`/api/runs/${encodeURIComponent(runId)}`);
		if (state.pollingRunId !== runId) return;
		state.pollErrors = 0;
		state.activeRun = run;
		state.starting = false;
		updateActiveRunsFromRun(run);
		if (state.selectedCaseId === run.case_id) {
			if (run.result) {
				if (state.detail) state.detail.latest = run.result;
			}
		}
		render();
		if (isRunLive(run)) {
			state.pollTimer = setTimeout(() => pollRun(runId), 900);
			return;
		}
		state.pollingRunId = null;
		state.pollTimer = null;
		state.starting = false;
		if (run.status === 'completed') {
			const conclusion = run.result && run.result.conclusion ? ` · ${run.result.conclusion}` : '';
			toast(`样本 ${run.case_id} DeepSeek 审查完成${conclusion}`, 'success');
		} else {
			toast(`样本 ${run.case_id} DeepSeek 审查失败：${run.error || '未知错误'}`, 'error');
		}
		try { await refreshOverview(); } catch (_) { /* 下一次刷新再处理 */ }
		if (state.selectedCaseId === run.case_id) {
			try {
				const detail = await api(`/api/cases/${encodeURIComponent(run.case_id)}`);
				if (state.selectedCaseId === run.case_id) state.detail = detail;
			} catch (_) { /* 保留当前结果 */ }
		}
		await loadEvaluations();
		render();
	} catch (e) {
		if (state.pollingRunId !== runId) return;
		state.pollErrors += 1;
		if (e.status === 404 || state.pollErrors >= 5) {
			state.pollingRunId = null;
			state.pollTimer = null;
			state.starting = false;
			toast(`任务状态获取失败：${e.message}`, 'error');
			render();
			return;
		}
		state.pollTimer = setTimeout(() => pollRun(runId), 1600);
	}
}

async function attachRun(runId) {
	if (!runId) return;
	state.pollingRunId = runId;
	state.starting = true;
	state.pollErrors = 0;
	if (state.pollTimer) clearTimeout(state.pollTimer);
	render();
	await pollRun(runId);
}

function scrollActiveCaseIntoView() {
	if (window.innerWidth > 980) return;
	requestAnimationFrame(() => {
		const list = document.getElementById('caseList');
		const active = list ? list.querySelector('.case-item.active') : null;
		if (!list || !active || list.scrollWidth <= list.clientWidth + 4) return;
		const target = active.offsetLeft - (list.clientWidth - active.offsetWidth) / 2;
		list.scrollTo({ left: Math.max(0, target), behavior: 'smooth' });
	});
}

async function startAudit() {
	if (!state.selectedCaseId || state.starting) return;
	const cfg = state.config || {};
	if (!cfg.ready) {
		toast(cfg.error || 'DeepSeek API 未配置，无法启动审查', 'error');
		return;
	}
	if (anyActiveRun()) {
		toast('已有 DeepSeek 审查任务正在执行，请等待完成或选择正在运行的样本。', 'info');
		return;
	}
	state.starting = true;
	render();
	try {
		const data = await api('/api/runs', { method: 'POST', body: { case_id: state.selectedCaseId, ablation: state.ablation } });
		const meta = (state.overview && state.overview.stages) || [];
		state.activeRun = {
			run_id: data.run_id,
			case_id: state.selectedCaseId,
			ablation: state.ablation,
			status: 'queued',
			progress: 0,
			current_stage: null,
			message: data.message || '任务已进入队列',
			stages: meta.map((s) => ({ ...s, status: 'pending', summary: '', duration: 0, error: null, retries: 0 })),
			events: [],
			timeline: [],
			retry_records: [],
			result: null,
			case: state.detail && state.detail.case ? state.detail.case : {}
		};
		state.activeRuns = [{ run_id: data.run_id, case_id: state.selectedCaseId, status: 'queued', message: state.activeRun.message }];
		render();
		await attachRun(data.run_id);
	} catch (e) {
		if (e.status === 409 && e.detail && e.detail.run_id) {
			toast(e.detail.message || '该样本正在审查，已连接到当前任务', 'info');
			await attachRun(e.detail.run_id);
		} else {
			state.starting = false;
			toast(e.message || 'DeepSeek 审查启动失败', 'error');
			render();
		}
	}
}

async function refreshEvaluations() {
	if (state.evalLoading) return;
	state.evalLoading = true;
	state.lastPanelHtml = null;
	render();
	try {
		state.evaluations = await api('/api/evaluations');
		toast('评测看板已刷新', 'success');
	} catch (e) {
		toast(`评测数据加载失败：${e.message}`, 'error');
	} finally {
		state.evalLoading = false;
		render();
	}
}

/* ============================================================
   Event handlers
   ============================================================ */
function bindEvents() {
	document.addEventListener('click', (event) => {
		const target = event.target;
		const close = target.closest && target.closest('[data-close-modal]');
		if (close) {
			if (close.dataset.closeModal === 'backdrop' && target !== close) return;
			state.modal = null;
			renderModal();
			return;
		}
		const caseBtn = target.closest && target.closest('[data-case-id]');
		if (caseBtn) { selectCase(caseBtn.dataset.caseId); return; }
		const tabBtn = target.closest && target.closest('[data-tab]');
		if (tabBtn) {
			const tab = tabBtn.dataset.tab;
			state.activeTab = tab;
			state.lastPanelHtml = null;
			state.lastPanelTab = null;
			render();
			if (tab === 'evaluation' && !state.evaluations && !state.evalLoading) {
				loadEvaluations().then(() => render());
			}
			return;
		}
		const actionBtn = target.closest && target.closest('[data-action]');
		if (actionBtn) {
			const action = actionBtn.dataset.action;
			if (action === 'run') { startAudit(); return; }
			if (action === 'refresh-eval') { refreshEvaluations(); return; }
		}
		const filterBtn = target.closest && target.closest('[data-filter]');
		if (filterBtn) {
			state.findingsFilter = filterBtn.dataset.filter;
			state.lastPanelHtml = null;
			render();
			return;
		}
		const scanBtn = target.closest && target.closest('[data-scan-case]');
		if (scanBtn) {
			state.modal = {
				caseId: scanBtn.dataset.scanCase,
				fileId: scanBtn.dataset.scanFile,
				label: scanBtn.dataset.scanLabel || '扫描件'
			};
			renderModal();
			return;
		}
		const stageBtn = target.closest && target.closest('[data-stage]');
		if (stageBtn) {
			state.activeTab = 'workflow';
			state.lastPanelHtml = null;
			state.lastPanelTab = null;
			render();
			return;
		}
	});
	document.addEventListener('change', (event) => {
		if (event.target && event.target.id === 'ablationSelect') {
			state.ablation = event.target.value;
		}
	});
	window.addEventListener('hashchange', () => {
		const caseId = location.hash.replace(/^#/, '');
		if (/^S\d{2}$/.test(caseId) && caseId !== state.selectedCaseId) {
			selectCase(caseId, { pushHash: false });
		}
	});
	document.addEventListener('keydown', (event) => {
		if (event.key === 'Escape' && state.modal) {
			state.modal = null;
			renderModal();
		}
	});
}

function render() {
	if (!state.overview) {
		const panel = document.getElementById('panel');
		if (panel) panel.innerHTML = `<div class="loading-screen"><div class="loading-ring"></div><div>正在加载 DeepSeek 授信审查工作台…</div></div>`;
		return;
	}
	renderSidebar();
	renderConfigAlert();
	renderHero();
	renderMetrics();
	renderPipeline();
	renderTabs();
	renderPanel();
	updateRunButton();
}

async function init() {
	bindEvents();
	render();
	try {
		await refreshOverview();
		const select = document.getElementById('ablationSelect');
		if (select) select.value = state.ablation;
		const hashCase = location.hash.replace(/^#/, '');
		const firstCase = state.cases.find((c) => c.case_id === hashCase) || state.cases[0];
		if (firstCase) await selectCase(firstCase.case_id, { pushHash: false });
		else render();
		loadEvaluations().then(() => render());
	} catch (e) {
		state.loading = false;
		const panel = document.getElementById('panel');
		if (panel) {
			panel.innerHTML = `<div class="alert alert-error"><span>${icon('alert-triangle', 19)}</span><div><div class="alert-title">工作台加载失败</div><div>${esc(e.message || '无法连接后端服务')}</div><div class="small" style="margin-top:4px">请确认已运行 <code>python src/main.py web</code>。</div></div></div>`;
		}
		const hero = document.getElementById('caseHero');
		if (hero) hero.innerHTML = '';
	}
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
else init();
