import { getState, subscribe, setProvider } from '../store/appStore';
import { getRoute, navigate, type RouteName } from '../router';
import { el } from './common';

const items: { name: RouteName; label: string }[] = [
  { name: 'home', label: '首页' },
  { name: 'courses', label: '课程库' },
  { name: 'course-detail', label: '课程详情' },
  { name: 'practice', label: '练习页' },
  { name: 'review', label: '复习页' },
  { name: 'records', label: '训练记录' },
];

export function renderShell(content: HTMLElement): HTMLElement {
  const state = getState();
  const { route } = getRoute();

  const nav = el('aside', { className: 'nav' });
  const brand = el('div', { className: 'brand' }, [
    '职业训练台',
    el('small', {}, ['MVP']),
  ]);
  nav.append(brand);

  items.forEach((item) => {
    const btn = el('button', { className: item.name === route ? 'active' : '' }, [item.label]);
    btn.addEventListener('click', () => navigate(item.name));
    nav.append(btn);
  });

  nav.append(
    el('div', { className: 'meta' }, ['单用户 / 本地优先 / mock adapter'])
  );

  const topbar = el('div', { className: 'topbar' });
  const left = el('div', { className: 'left' });
  const courseName = state.currentCourse?.name ?? '未选择课程';
  left.append(
    el('span', { className: 'pill' }, [`当前课程：${courseName}`]),
    el('span', { className: 'pill' }, [`Provider：${state.provider}`]),
    el('span', { className: 'pill' }, [`保存状态：${state.saveStatus === 'synced' ? '已同步' : state.saveStatus === 'saving' ? '保存中' : '错误'}`])
  );

  const right = el('div', { className: 'right' });
  const providerSelect = el('select', { style: 'width:auto;min-width:120px;' }) as HTMLSelectElement;
  ['fake', 'claude-codex', 'kimi', 'codewhale'].forEach((p) => {
    const opt = el('option', { value: p }, [p]);
    if (p === state.provider) opt.setAttribute('selected', 'selected');
    providerSelect.append(opt);
  });
  providerSelect.addEventListener('change', () => setProvider(providerSelect.value));
  right.append(providerSelect);

  topbar.append(left, right);

  const main = el('main', { className: 'main' });
  main.append(topbar, content);

  const shell = el('div', { className: 'shell' }, [nav, main]);

  subscribe(() => {
    const newState = getState();
    const newRoute = getRoute().route;
    Array.from(nav.querySelectorAll('button')).forEach((btn, idx) => {
      btn.className = items[idx].name === newRoute ? 'active' : '';
    });
    left.childNodes[0].textContent = `当前课程：${newState.currentCourse?.name ?? '未选择课程'}`;
    left.childNodes[1].textContent = `Provider：${newState.provider}`;
    left.childNodes[2].textContent = `保存状态：${newState.saveStatus === 'synced' ? '已同步' : newState.saveStatus === 'saving' ? '保存中' : '错误'}`;
  });

  return shell;
}
