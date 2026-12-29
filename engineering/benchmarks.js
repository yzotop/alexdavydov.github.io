(() => {
  const el = id => document.getElementById(id)
  const metrics = JSON.parse(el('measurements').textContent)
  const [job, wait, service] = metrics.queue.reduce((a,b)=>a[1]>b[1]?a:b)
  const studies = {
    queue: {
      scope: 'Copilot · Earlier CPU run · Not RET-09',
      title: 'Waiting took longer than execution.',
      note: 'The “'+job+'” request waited '+wait.toFixed(2)+' s before running for '+service.toFixed(2)+' s. One warm CPU worker processed four jobs. Totals exclude client backoff.',
      unit: 'Total time per accepted job · seconds',
      series: ['Waiting', 'In service'],
      rows: metrics.queue,
      label: (total) => total.toFixed(2)+' s',
      path: '/engineering/trusted-metrics/#queue'
    },
    search: {
      scope: 'Metric Knowledge MCP · Synthetic',
      title: 'Title search led by one pass.',
      note: 'It also returned sources for two unsupported questions. Scoped search avoided both errors but missed three useful hits. These questions were reused during development.',
      unit: 'Passed cases · 36 questions',
      series: ['Relevant first result','Correct abstention'],
      rows: metrics.search,
      limit: 36,
      label: total => total+' / 36',
      path: '/engineering/metric-knowledge/#comparison'
    },
    memo: {
      scope: 'Experiment Reviewer · Synthetic memos',
      title: 'The reviewer missed or misread 15 of 68 claims.',
      note: 'It matched all 36 claims in controlled pairs and 17 of 32 in the other memos. Wording and claim types both varied. This breakdown came after the run.',
      unit: 'Exact extraction and verdict · 24 test memos',
      series: ['Matched', 'Missed or misread'],
      rows: metrics.memo,
      label: (total, matched) => matched+' / '+total,
      path: '/engineering/experiment-reviewer/#benchmark'
    },
    rebuild: {
      scope: 'SourceWatch · Simulation',
      title: 'One early snapshot saved a step.',
      note: 'The input diverged at delivery two. A snapshot after the third event was too late. The verified reference let me rebuild from the first snapshot or from scratch.',
      unit: 'After a swap · 4 deliveries',
      series: ['Kept','Replayed'],
      rows: metrics.rebuild,
      label: (total, kept) => (total-kept)+' replayed',
      path: '/engineering/sourcewatch/?order=swapped#rebuild'
    }
  }
  function bar(start, length, color) {
    const part = document.createElementNS('http://www.w3.org/2000/svg','rect')
    part.setAttribute('x', start+'%')
    part.setAttribute('width', length+'%')
    part.setAttribute('height','100%')
    part.setAttribute('fill',color)
    return part
  }
  const buttons=document.querySelectorAll('[data-study]')
  function display(key) {
    const study=studies[key]
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.study===key)))
    el('scope').textContent=study.scope
    el('finding').textContent=study.title
    el('limit').textContent=study.note
    el('unit').textContent=study.unit
    el('inspect').href=study.path
    const max=study.limit || Math.max(...study.rows.map(([,a,b])=>a+b))
    el('bars').replaceChildren()
    for(const [name,a,b] of study.rows) {
      const row=document.createElement('div')
      row.className='barRow'
      const chart=document.createElementNS('http://www.w3.org/2000/svg','svg')
      const description=study.series.map((s,i)=>s+' '+[a,b][i]).join(', ')
      chart.setAttribute('role','img')
      chart.setAttribute('aria-label',description)
      row.title=description
      chart.append(bar(0,100,'#dfe6f5'),bar(0,100*a/max,'#244ffa'),bar(100*a/max,100*b/max,'#99acef'))
      const value=document.createElement('b')
      value.textContent=study.label(a+b,a)
      row.append(name,chart,value)
      el('bars').append(row)
    }
    el('legend').replaceChildren(...study.series.map(text=>{
      const item=document.createElement('span')
      item.append(document.createElement('i'), text)
      return item
    }))
  }
  buttons.forEach(button=>button.onclick=()=>display(button.dataset.study))
  display('queue')
})()
