import type { Course, Module, KnowledgePoint } from '../types';
import { call } from '../api/client';
import { renderCard, renderEmpty, renderError, renderLoading, el, toast } from '../ui/common';
import { renderTextarea } from '../ui/forms';
import { renderGeneratePanel } from './generatePanel';

export function renderCourseDetail(params: Record<string, string>): HTMLElement {
  const courseId = params.course_id;
  const wrap = el('div');
  const state = {
    data: null as (Course & { modules: Module[]; knowledge_points: KnowledgePoint[] }) | null,
    loading: true,
    error: null as string | null,
  };

  async function load() {
    if (!courseId) {
      state.error = '缺少课程 ID';
      state.loading = false;
      update();
      return;
    }
    state.loading = true;
    state.error = null;
    update();
    try {
      state.data = await call((a) => a.getCourse(courseId));
    } catch (e) {
      state.error = e instanceof Error ? e.message : '加载失败';
    } finally {
      state.loading = false;
    }
    update();
  }

  async function createModule(title: string) {
    await call((a) => a.createModule(courseId, { title }));
    toast('章节创建成功');
    load();
  }

  async function createKnowledgePoint(moduleId: string, title: string) {
    await call((a) => a.createKnowledgePoint(moduleId, { title }));
    toast('知识点创建成功');
    load();
  }

  async function updateModuleStatus(moduleId: string, status: string) {
    await call((a) => a.updateModule(moduleId, { status: status as any }));
    toast('章节状态已更新');
    load();
  }

  function openGeneratePanel(module: Module) {
    const panel = renderGeneratePanel(courseId, module, () => load());
    wrap.append(panel);
  }

  function update() {
    wrap.innerHTML = '';
    wrap.append(
      el('div', { className: 'page-title' }, [
        el('div', {}, [
          el('h1', {}, [state.data?.name ?? '课程详情']),
          el('p', {}, ['章节树、知识点、错题与出题入口都在这里。']),
        ]),
      ])
    );

    if (state.loading) {
      wrap.append(renderLoading());
      return;
    }
    if (state.error) {
      wrap.append(renderError(state.error, load));
      return;
    }
    if (!state.data) {
      wrap.append(renderEmpty());
      return;
    }

    const { modules: mods, knowledge_points: allKps } = state.data;

    const treeBody = el('div', { className: 'card-body' });
    if (mods.length === 0) {
      treeBody.append(renderEmpty('暂无章节', { label: '新增章节', onClick: () => {
        const title = prompt('章节标题');
        if (title) createModule(title);
      } }));
    } else {
      mods.forEach((m) => {
        const kps = allKps.filter((kp) => kp.module_id === m.id);
        const sec = el('div', { className: 'section' }, [
          el('div', {}, [
            el('strong', {}, [m.title]),
            el('span', { className: 'muted', style: 'margin-left:8px;' }, [`${kps.length} 个知识点`]),
          ]),
          el('div', { className: 'btn-row', style: 'margin-top:8px;' }, [
            el('button', { className: 'btn primary' }, ['生成题目']),
            el('button', { className: 'btn' }, ['添加知识点']),
            el('select', { className: 'btn' }, [
              el('option', { value: '' }, ['切换状态']),
              el('option', { value: 'not_started' }, ['未开始']),
              el('option', { value: 'learning' }, ['学习中']),
              el('option', { value: 'mastered' }, ['已掌握']),
              el('option', { value: 'reviewing' }, ['复习中']),
            ]),
          ]),
        ]);
        const genBtn = sec.querySelector('button:nth-child(1)') as HTMLButtonElement;
        const addKpBtn = sec.querySelector('button:nth-child(2)') as HTMLButtonElement;
        const statusSelect = sec.querySelector('select') as HTMLSelectElement;
        genBtn.addEventListener('click', () => openGeneratePanel(m));
        addKpBtn.addEventListener('click', () => {
          const title = prompt('知识点标题');
          if (title) createKnowledgePoint(m.id, title);
        });
        statusSelect.addEventListener('change', () => {
          if (statusSelect.value) updateModuleStatus(m.id, statusSelect.value);
        });
        treeBody.append(sec);
      });
    }

    const currentModule = mods[0];
    const currentKps = currentModule ? allKps.filter((kp) => kp.module_id === currentModule.id) : [];

    const moduleBody = el('div', { className: 'card-body' });
    if (!currentModule) {
      moduleBody.append(renderEmpty('请选择章节'));
    } else {
      moduleBody.append(
        el('div', { className: 'section' }, [
          el('h4', {}, ['知识点']),
          el('ul', { className: 'list' }, currentKps.map((kp) => el('li', {}, [`${kp.title} （掌握度 ${kp.mastery_level}%）`]))),
        ]),
        el('div', { className: 'section' }, [
          el('h4', {}, ['章节备注']),
          (() => {
            const ta = renderTextarea('', currentModule.note ?? '', { placeholder: '补充理解、易错点、面试说法', rows: 3 });
            const save = el('button', { className: 'btn primary', style: 'margin-top:8px;' }, ['保存备注']);
            save.addEventListener('click', () => updateModuleStatus(currentModule.id, currentModule.status));
            return el('div', {}, [ta.row, save]);
          })(),
        ])
      );
    }

    const rightBody = el('div', { className: 'card-body' });
    rightBody.append(
      el('div', { className: 'section' }, [el('strong', {}, ['最近错题']), el('div', { className: 'muted' }, ['0 道'])]),
      el('div', { className: 'section' }, [el('strong', {}, ['最近练习']), el('div', { className: 'muted' }, ['0 次'])]),
      el('div', { className: 'section' }, [el('strong', {}, ['章节状态']), el('div', { className: 'muted' }, [currentModule?.status ?? '—'])])
    );

    const grid = el('div', { className: 'grid-3' }, [
      renderCard('章节树', treeBody, el('span', { className: 'tag' }, ['可展开'])),
      renderCard(currentModule?.title ?? '当前章节', moduleBody, el('span', { className: 'tag good' }, ['掌握度 —'])),
      renderCard('右侧辅助区', rightBody),
    ]);

    wrap.append(grid);
  }

  load();
  return wrap;
}
