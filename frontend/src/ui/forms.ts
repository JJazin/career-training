import { el } from './common';

export function renderInput(label: string, value: string, opts: { type?: string; placeholder?: string } = {}) {
  const row = el('div', { className: 'form-row' });
  row.append(el('label', {}, [label]));
  const input = el('input', { type: opts.type || 'text', value, placeholder: opts.placeholder || '' }) as HTMLInputElement;
  row.append(input);
  return { row, input };
}

export function renderTextarea(label: string, value: string, opts: { placeholder?: string; rows?: number } = {}) {
  const row = el('div', { className: 'form-row' });
  row.append(el('label', {}, [label]));
  const textarea = el('textarea', { placeholder: opts.placeholder || '', rows: String(opts.rows || 5) }) as HTMLTextAreaElement;
  textarea.value = value;
  row.append(textarea);
  return { row, textarea };
}

export function renderSelect(label: string, options: { value: string; label: string }[], value: string) {
  const row = el('div', { className: 'form-row' });
  row.append(el('label', {}, [label]));
  const select = el('select') as HTMLSelectElement;
  options.forEach((opt) => {
    const option = el('option', { value: opt.value }, [opt.label]);
    if (opt.value === value) option.setAttribute('selected', 'selected');
    select.append(option);
  });
  row.append(select);
  return { row, select };
}
