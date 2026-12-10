const comparison = document.getElementById('comparison');
const status = document.getElementById('status');
const refresh = document.getElementById('refresh');

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function outcomeLabel(outcome) {
  return { passed: 'Passed', failed: 'Failed' }[outcome] ?? 'Result unavailable';
}

function statusLabel(workflow) {
  if (!workflow.tests.length) return 'No linked test';
  return { passed: 'Verified', failed: 'Test failed', missing: 'Needs evidence' }[workflow.status];
}

function renderTest(test) {
  const item = element('li', 'test');
  item.append(element('code', 'test-id', test.id), element('span', 'test-name', test.name));
  if (!test.current) {
    item.append(element('p', 'run missing', 'No run recorded for this candidate.'));
    if (test.earlier) {
      const { candidate, id, outcome } = test.earlier;
      item.append(element('p', 'history', `${candidate} · ${id} · ${outcomeLabel(outcome)} (earlier candidate)`));
    }
    return item;
  }

  const { id, outcome, attempt, candidate } = test.current;
  item.append(element('p', `run ${test.status}`,
    `${candidate} · ${id} · Attempt ${attempt} · ${outcomeLabel(outcome)}`));
  for (const prior of test.runs.slice(1)) {
    item.append(element('p', 'history',
      `${prior.id} · Attempt ${prior.attempt} · ${outcomeLabel(prior.outcome)}`));
  }
  return item;
}

function renderWorkflow(candidate, workflow) {
  const details = element('details', 'workflow');
  details.open = true;
  const summary = element('summary', 'workflow-heading');
  summary.append(element('strong', '', workflow.name),
    element('span', `badge ${workflow.status}`, statusLabel(workflow)));
  details.append(summary);

  const trace = element('ol', 'trace');
  const steps = [
    ['Candidate', candidate.id],
    ['Changes', workflow.routes.join(', ')],
    ['Used by', workflow.name],
    ['Covered by', workflow.tests.map(test => test.id).join(', ') || 'No linked test'],
  ];
  for (const [relation, value] of steps) {
    const item = element('li', '');
    item.append(element('span', 'relation', relation), element('span', 'trace-value', value));
    trace.append(item);
  }
  details.append(trace);
  if (workflow.tests.length) {
    const tests = element('ul', 'test-list');
    tests.append(...workflow.tests.map(renderTest));
    details.append(tests);
  }
  return details;
}

function renderCandidate(candidate) {
  const card = element('article', 'candidate');
  const header = element('header', 'candidate-header');
  const meta = element('div', 'candidate-meta');
  const total = candidate.workflows.length;
  const coverage = total ? `${candidate.passed}/${total} verified` : 'No modeled impact';
  const badge = total === 0 ? 'neutral' : candidate.passed === total ? 'passed' : 'missing';
  meta.append(element('code', 'candidate-id', candidate.id), element('span', `badge ${badge}`, coverage));
  header.append(meta, element('h2', '', candidate.title),
    element('p', 'revision', `Revision ${candidate.revision}`));
  card.append(header);

  const scope = element('section', 'scope');
  const endpoints = candidate.endpoints.length;
  scope.append(element('p', 'scope-count',
    `${endpoints} changed ${endpoints === 1 ? 'endpoint' : 'endpoints'} · ${total} impacted ${total === 1 ? 'workflow' : 'workflows'}`));
  for (const route of candidate.endpoints) scope.append(element('code', 'route', route));
  card.append(scope);

  const workflows = element('div', 'workflows');
  workflows.append(...candidate.workflows.map(workflow => renderWorkflow(candidate, workflow)));
  if (!total) workflows.append(element('p', 'history', 'No linked workflows found.'));
  card.append(workflows);
  return card;
}

async function loadComparison() {
  refresh.disabled = true;
  status.textContent = 'Querying the local Relate store…';
  comparison.setAttribute('aria-busy', 'true');
  try {
    const response = await fetch('/api/comparison', { cache: 'no-store' });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    comparison.replaceChildren(...data.candidates.map(renderCandidate));
    status.textContent = data.candidates.length
      ? `${data.candidates.length} candidates loaded from Relate` : 'No comparison candidates are in this store.';
  } catch (error) {
    comparison.replaceChildren();
    status.textContent = error.message;
  } finally {
    refresh.disabled = false;
    comparison.setAttribute('aria-busy', 'false');
  }
}
refresh.addEventListener('click', loadComparison);
loadComparison();
