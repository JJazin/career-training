import './styles/main.css';
import { initRouter, getRoute, type RouteName } from './router';
import { renderShell } from './ui/shell';
import { renderHome } from './pages/home';
import { renderCourses } from './pages/courses';
import { renderCourseDetail } from './pages/courseDetail';
import { renderPractice } from './pages/practice';
import { renderReview } from './pages/review';
import { renderRecords } from './pages/records';

const app = document.getElementById('app')!;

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
let lastRoute = getRoute().route;
setInterval(() => {
  const r = getRoute().route;
  if (r !== lastRoute) {
    lastRoute = r;
    render();
  }
}, 50);
