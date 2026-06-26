export type RouteName =
  | 'home'
  | 'courses'
  | 'course-detail'
  | 'practice'
  | 'review'
  | 'records';

const routes: Record<RouteName, boolean> = {
  home: true,
  courses: true,
  'course-detail': true,
  practice: true,
  review: true,
  records: true,
};

let current: RouteName = 'home';
const listeners = new Set<(route: RouteName, params: Record<string, string>) => void>();

export function getRoute(): { route: RouteName; params: Record<string, string> } {
  const hash = window.location.hash.replace(/^#/, '') || '/';
  const [path, search] = hash.split('?');
  const params: Record<string, string> = {};
  if (search) {
    new URLSearchParams(search).forEach((value, key) => {
      params[key] = value;
    });
  }
  const name = (path.replace(/^\//, '') || 'home') as RouteName;
  return { route: routes[name] ? name : 'home', params };
}

export function navigate(route: RouteName, params: Record<string, string> = {}) {
  const search = new URLSearchParams(params).toString();
  window.location.hash = '#' + (route === 'home' ? '/' : `/${route}`) + (search ? '?' + search : '');
}

export function subscribe(fn: (route: RouteName, params: Record<string, string>) => void) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

function update() {
  const { route, params } = getRoute();
  current = route;
  listeners.forEach((fn) => fn(route, params));
}

export function initRouter() {
  window.addEventListener('hashchange', update);
  update();
}

export function getCurrentRoute() {
  return current;
}
