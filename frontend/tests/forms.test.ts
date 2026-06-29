import { describe, expect, it, beforeEach } from 'vitest';
import { renderInput, renderSelect, renderTextarea } from '../src/ui/forms';

type Attrs = Record<string, string>;

function makeElement(tag: string) {
  const node: any = {
    tagName: tag.toUpperCase(),
    attrs: {} as Attrs,
    children: [] as any[],
    style: {},
    className: '',
    value: '',
    disabled: false,
    textContent: '',
    setAttribute(name: string, value: string) {
      this.attrs[name] = value;
      if (name === 'id') this.id = value;
      if (name === 'for') this.htmlFor = value;
    },
    append(...nodes: any[]) {
      this.children.push(...nodes);
    },
    querySelectorAll() {
      return [];
    },
  };
  return node;
}

beforeEach(() => {
  (globalThis as any).document = {
    createElement: makeElement,
    body: makeElement('body'),
  };
});

describe('render forms', () => {
  it('binds input label to input id', () => {
    const field = renderInput('课程名', '测试');
    expect(field.row.children[0].attrs.for).toBe(field.input.id);
    expect(field.input.attrs.id).toBe(field.input.id);
  });

  it('binds textarea label to textarea id', () => {
    const field = renderTextarea('备注', '内容');
    expect(field.row.children[0].attrs.for).toBe(field.textarea.id);
    expect(field.textarea.attrs.id).toBe(field.textarea.id);
  });

  it('binds select label to select id', () => {
    const field = renderSelect('来源', [{ value: 'manual', label: '手动' }], 'manual');
    expect(field.row.children[0].attrs.for).toBe(field.select.id);
    expect(field.select.attrs.id).toBe(field.select.id);
  });
});
