import { el } from './common';

let fieldIdSeq = 0;

function nextFieldId(prefix: string) {
  fieldIdSeq += 1;
  return `${prefix}-${fieldIdSeq}`;
}

export function renderInput(label: string, value: string, opts: { type?: string; placeholder?: string } = {}) {
  const row = el('div', { className: 'form-row' });
  const id = nextFieldId('field');
  row.append(el('label', { for: id }, [label]));
  const input = el('input', { id, type: opts.type || 'text', value, placeholder: opts.placeholder || '' }) as HTMLInputElement;
  row.append(input);
  return { row, input };
}

export function renderTextarea(label: string, value: string, opts: { placeholder?: string; rows?: number } = {}) {
  const row = el('div', { className: 'form-row' });
  const id = nextFieldId('field');
  row.append(el('label', { for: id }, [label]));
  const textarea = el('textarea', { id, placeholder: opts.placeholder || '', rows: String(opts.rows || 5) }) as HTMLTextAreaElement;
  textarea.value = value;
  row.append(textarea);
  return { row, textarea };
}

export function renderSelect(label: string, options: { value: string; label: string }[], value: string) {
  const row = el('div', { className: 'form-row' });
  const id = nextFieldId('field');
  row.append(el('label', { for: id }, [label]));
  const select = el('select', { id }) as HTMLSelectElement;
  options.forEach((opt) => {
    const option = el('option', { value: opt.value }, [opt.label]);
    if (opt.value === value) option.setAttribute('selected', 'selected');
    select.append(option);
  });
  row.append(select);
  return { row, select };
}
