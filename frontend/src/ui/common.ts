export function el(tag: string, attrs: Record<string, string> = {}, children: (Node | string)[] = []): HTMLElement {
  const node = document.createElement(tag);
  Object.entries(attrs).forEach(([k, v]) => {
    if (k === 'className') node.className = v;
    else if (k === 'innerHTML') node.innerHTML = v;
    else node.setAttribute(k, v);
  });
  children.forEach((c) => node.append(c));
  return node;
}

export function renderEmpty(message = '暂无数据', action?: { label: string; onClick: () => void }) {
  const wrap = el('div', { className: 'empty' }, [message]);
  if (action) {
    const btn = el('button', { className: 'btn primary' }, [action.label]);
    btn.style.marginTop = '12px';
    btn.addEventListener('click', action.onClick);
    wrap.append(btn);
  }
  return wrap;
}

export function renderLoading(message = '加载中...') {
  return el('div', { className: 'loading' }, [message]);
}

export function renderError(message: string, onRetry?: () => void) {
  const wrap = el('div', { className: 'error' }, [message]);
  if (onRetry) {
    const btn = el('button', { className: 'btn primary' }, ['重试']);
    btn.style.marginTop = '12px';
    btn.addEventListener('click', onRetry);
    wrap.append(btn);
  }
  return wrap;
}

export function renderCard(title: string, body: Node, extra?: Node) {
  const head = el('div', { className: 'card-head' }, [el('h3', {}, [title])]);
  if (extra) head.append(extra);
  return el('div', { className: 'card' }, [head, body]);
}

export function renderTable(headers: string[], rows: (string | Node)[][], onRowClick?: (idx: number) => void) {
  const table = el('table', { className: 'table' });
  const thead = el('thead');
  const trh = el('tr');
  headers.forEach((h) => trh.append(el('th', {}, [h])));
  thead.append(trh);
  const tbody = el('tbody');
  rows.forEach((row, idx) => {
    const tr = el('tr');
    if (onRowClick) {
      tr.style.cursor = 'pointer';
      tr.addEventListener('click', () => onRowClick(idx));
    }
    row.forEach((cell) => tr.append(el('td', {}, [typeof cell === 'string' ? cell : cell])));
    tbody.append(tr);
  });
  table.append(thead, tbody);
  return table;
}

export function toast(message: string) {
  const node = el('div', { className: 'toast' }, [message]);
  document.body.append(node);
  setTimeout(() => node.remove(), 2000);
}

export function confirmDialog(message: string, onConfirm: () => void) {
  const overlay = el('div', { className: 'dialog-overlay' });
  const dialog = el('div', { className: 'dialog' });
  const head = el('div', { className: 'dialog-head' }, [el('h3', {}, ['确认'])]);
  const body = el('div', { className: 'dialog-body' }, [message]);
  const actions = el('div', { className: 'btn-row' });
  const cancel = el('button', { className: 'btn' }, ['取消']);
  const ok = el('button', { className: 'btn primary' }, ['确认']);
  cancel.addEventListener('click', () => overlay.remove());
  ok.addEventListener('click', () => {
    overlay.remove();
    onConfirm();
  });
  actions.append(cancel, ok);
  body.append(actions);
  dialog.append(head, body);
  overlay.append(dialog);
  document.body.append(overlay);
}
