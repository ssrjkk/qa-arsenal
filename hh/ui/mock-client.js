const form = document.querySelector('form');
if (form) {
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form));
    const error = document.querySelector('.error-message');
    const showError = (text) => {
      error.textContent = text;
      error.style.display = 'block';
    };
    const register = form.id === 'register-form';
    if (register && data.password !== data.confirmPassword) return showError('Passwords differ');
    const response = await fetch(register ? '/api/auth/register' : '/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    const result = await response.json();
    if (!response.ok) return showError(result.message);
    error.style.display = 'none';
    if (!register) return location.assign('/todos');
    const success = document.querySelector('.success-message');
    success.textContent = 'Registered';
    success.style.display = 'block';
  });
}

const input = document.querySelector('#new-todo');
if (input) {
  const list = document.querySelector('.todo-list');
  let activeFilter = 'all';
  function refresh() {
    const rows = Array.from(list.children);
    let active = 0;
    for (const row of rows) {
      const checked = row.querySelector('input').checked;
      if (!checked) active++;
      row.hidden = activeFilter === 'active' ? checked : activeFilter === 'completed' && !checked;
    }
    document.querySelector('.todo-count').textContent = active + ' items left';
    document.querySelector('.empty-state').style.display = rows.length ? 'none' : 'block';
  }
  async function remove(row) {
    const result = await fetch('/api/todos/' + row.dataset.id, { method: 'DELETE' });
    if (result.ok) row.remove();
    refresh();
  }
  function bind(row) {
    const box = row.querySelector('input');
    box.addEventListener('change', async () => {
      box.disabled = true;
      const result = await fetch('/api/todos/' + row.dataset.id + '/toggle', { method: 'POST' });
      box.checked = result.ok ? (await result.json()).completed : !box.checked;
      box.disabled = false;
      refresh();
    });
    row.querySelector('.delete').addEventListener('click', () => remove(row));
  }
  Array.from(list.children).forEach(bind);
  input.addEventListener('keydown', async (event) => {
    if (event.key !== 'Enter' || !input.value.trim()) return;
    const title = input.value.trim();
    input.value = '';
    const response = await fetch('/api/todos', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    });
    if (!response.ok) return;
    const todo = await response.json();
    const row = document.createElement('div');
    row.className = 'todo-item';
    row.dataset.id = todo.id;
    const box = document.createElement('input');
    box.type = 'checkbox';
    box.name = 'completed';
    const label = document.createElement('span');
    label.textContent = todo.title;
    const button = document.createElement('button');
    button.className = 'delete';
    button.textContent = '×';
    row.append(box, label, button);
    bind(row);
    list.append(row);
    refresh();
  });
  for (const key of ['all', 'completed', 'active']) {
    document.querySelector('.filter-' + key).addEventListener('click', () => {
      activeFilter = key;
      refresh();
    });
  }
  document.querySelector('.clear-completed').addEventListener('click', () => {
    for (const row of Array.from(list.children)) {
      if (row.querySelector('input').checked) remove(row);
    }
  });
  refresh();
}
