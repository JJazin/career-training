import './styles/main.css';
import { initRouter, getRoute, type RouteName } from './router';
import { setAdapter } from './api/client';
import { realAdapter } from './api/realAdapter';
import { mockAdapter } from './api/mockAdapter';
import { renderShell } from './ui/shell';
import { renderHome } from './pages/home';
import { renderCourses } from './pages/courses';
import { renderCourseDetail } from './pages/courseDetail';
import { renderPractice } from './pages/practice';
import { renderReview } from './pages/review';
import { renderRecords } from './pages/records';

const app = document.getElementById('app')!;

if (import.meta.env.VITE_USE_REAL_API === '1') {
  setAdapter(realAdapter);
} else {
  setAdapter(mockAdapter);
}

const pages: Record<RouteName, (params: Record<string, string>) => HTMLElement> = {
  home: renderHome,
  courses: renderCourses,
  'course-detail': renderCourseDetail,
  practice: renderPractice,
  review: renderReview,
  records: renderRecords,
};

function render() {
  const { route, params } = getRoute();
  const page = pages[route](params);
  app.innerHTML = '';
  app.append(renderShell(page));
}

initRouter();
render();

// re-render on route change
let lastHash = window.location.hash;
setInterval(() => {
  if (window.location.hash !== lastHash) {
    lastHash = window.location.hash;
    render();
  }
}, 50);
