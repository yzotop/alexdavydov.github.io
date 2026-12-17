// English replay of the five synthetic case_025 runs at AB Factory 69fd8760.
// The statuses and measurements come from reviewer.server.evaluate with periods=4.
(() => {
  const runs = {
  "original": {
    "claims": [
      "clarify_goal",
      "supported",
      "insufficient_evidence",
      "insufficient_evidence",
      "outside_scope"
    ],
    "rule": "insufficient_evidence",
    "weeks": [
      4.71
    ],
    "dau": null
  },
  "complete": {
    "claims": [
      "clarify_goal",
      "supported",
      "supported",
      "insufficient_evidence",
      "outside_scope"
    ],
    "rule": "insufficient_evidence",
    "weeks": [
      4.71
    ],
    "dau": -1
  },
  "breach": {
    "claims": [
      "clarify_goal",
      "supported",
      "contradicted",
      "insufficient_evidence",
      "outside_scope"
    ],
    "rule": "contradicted",
    "weeks": [
      4.71
    ],
    "dau": -3
  },
  "four_periods": {
    "claims": [
      "clarify_goal",
      "supported",
      "supported",
      "supported",
      "outside_scope"
    ],
    "rule": "supported",
    "weeks": [
      4.71,
      3.0,
      2.0,
      1.0
    ],
    "dau": -1
  },
  "reversal": {
    "claims": [
      "clarify_goal",
      "supported",
      "supported",
      "contradicted",
      "outside_scope"
    ],
    "rule": "contradicted",
    "weeks": [
      4.71,
      3.0,
      2.0,
      -1.0
    ],
    "dau": -1
  }
}
  const labels = {
    clarify_goal: 'Clarify', supported: 'Supported', insufficient_evidence: 'Missing data',
    outside_scope: 'Out of scope', contradicted: 'Contradicted'
  }
  const decisions = {
    supported: 'Criteria met', insufficient_evidence: 'Hold for evidence', contradicted: 'Criteria failed'
  }
  const notes = {
    original: 'Revenue per user rose 4.71% in week one. Request DAU for both groups and three more weeks of results before deciding on the tested group.',
    complete: 'Revenue per user rose 4.71% and both week-one guardrails passed. Wait for three more weeks to check whether the lift lasts.',
    breach: 'Daily active users fell 3%, beyond the 2% limit. Hold the rollout and investigate the drop, even with a 4.71% lift in revenue per user.',
    four_periods: 'The tested group met the numeric criteria in all four weeks. Review the experiment design before launch. A wider rollout needs separate evidence.',
    reversal: 'Revenue per user fell 1% in week four, below the required 0.5% gain. Investigate the reversal before considering a rollout.'
  }
  const duration = {
    insufficient_evidence: 'The exercise requires four consecutive weeks of at least 0.5% lift. Three weeks are missing.',
    supported: 'All four weeks cleared the 0.5% minimum lift. The effect shrank each week. Performance beyond week four remains unknown.',
    contradicted: 'The exercise requires at least 0.5% lift each week. Revenue per user fell 1% in week four.'
  }
  const guard = {
    insufficient_evidence: 'Click-through rate cleared its limit. The contract also requires daily active users (DAU) to fall by no more than 2%. Both groups lack DAU data.',
    supported: 'Click-through rate cleared its limit. Daily active users fell from 100,000 to 99,000, within the permitted 2% drop.',
    contradicted: 'Click-through rate cleared its limit. Daily active users fell from 100,000 to 97,000, a 3% drop against a 2% limit.'
  }
  const byId = id => document.getElementById(id)
  const select = byId('scenario')
  const signed = n => n == null ? '—' : (n > 0 ? '+' : '−') + Math.abs(n) + '%'
  const bars = {'4.71':'gain', '3':'mid', '2':'small', '1':'last', '-1':'low'}
  function render() {
    const key = select.value
    const {claims, rule, weeks, dau} = runs[key]
    const chart = byId('chart')
    const values = []
    Array.from(chart.children).forEach((bar, idx) => {
      const value = weeks[idx]
      bar.className = 'week ' + (bars[value] || 'blank')
      bar.querySelector('b').textContent = signed(value)
      values.push('Week ' + (idx+1) + ' ' + (value == null ? 'missing' : signed(value)))
    })
    chart.setAttribute('aria-label', values.join(', '))
    byId('dau').textContent = dau == null ? 'Missing' : signed(dau)
    byId('assumption').textContent = (key === 'original' ? 'Original synthetic data.' : 'Hypothetical data added.') +
      ' The four-week requirement is an extra assumption for this exercise.'
    document.querySelectorAll('.findings summary b').forEach((badge,i) => {
      badge.dataset.status = claims[i]
      badge.textContent = labels[claims[i]]
    })
    byId('tally').textContent = claims.filter(v=>v==='supported').length + ' of 5 supported'
    byId('guard').textContent = guard[claims[2]]
    byId('duration').textContent = duration[claims[3]]
    byId('verdict').textContent = decisions[rule]
    byId('verdict').dataset.status = rule
    byId('note').textContent = notes[key]
  }
  select.disabled = false
  select.addEventListener('change', render)
  render()
})()
