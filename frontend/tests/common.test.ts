import { beforeEach, describe, expect, it } from 'vitest';
import { el } from '../src/ui/common';

type Attrs = Record<string, string>;

function makeElement(tag: string) {
  const node: any = {
    tagName: tag.toUpperCase(),
    attrs: {} as Attrs,
    children: [] as any[],
    style: {},
    className: '',
    innerHTML: '',
    textContent: '',
    setAttribute(name: string, value: string) {
      this.attrs[name] = value;
    },
    append(...nodes: any[]) {
      this.children.push(...nodes);
      this.textContent += nodes.map((item) => String(item)).join('');
    },
    addEventListener() {},
  };
  return node;
}

beforeEach(() => {
  (globalThis as any).document = {
    createElement: makeElement,
    body: makeElement('body'),
  };
});

describe('el', () => {
  it('sets innerHTML as a property', () => {
    const node = el('div', { innerHTML: '<p>题干</p>' });
    expect(node.innerHTML).toBe('<p>题干</p>');
    expect((node as any).attrs.innerHTML).toBeUndefined();
  });
});
