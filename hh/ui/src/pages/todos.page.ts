import { Page } from '@playwright/test';
import { BasePage } from './base.page';

export interface TodoItem {
  id: string;
  title: string;
  completed: boolean;
}

export class TodosPage extends BasePage {
  private todoInput = '#new-todo';
  private todoList = '.todo-list';
  private todoItem = '.todo-list > div';
  private todoText = '.todo-list > div';
  private filterAll = 'button.filter-all';
  private filterActive = 'button.filter-active';
  private filterCompleted = 'button.filter-completed';
  private clearCompleted = 'button.clear-completed';
  private todoCount = '.todo-count';
  private emptyState = '.empty-state';

  constructor(page: Page, baseURL: string = '') {
    super(page, baseURL);
  }

  async navigate(): Promise<void> {
    await super.navigate('/todos');
    await this.waitForPageLoad();
  }

  async addTodo(title: string): Promise<void> {
    await this.page.fill(this.todoInput, title);
    await this.page.press(this.todoInput, 'Enter');
    await this.page.getByText(title, { exact: true }).first().waitFor();
  }

  async addMultipleTodos(titles: string[]): Promise<void> {
    for (const title of titles) {
      await this.addTodo(title);
    }
  }

  async getTodoItems(): Promise<TodoItem[]> {
    return this.page.locator(this.todoItem).evaluateAll((rows) =>
      rows.map((row) => ({
        id: row.getAttribute('data-id') ?? '',
        title: row.querySelector('span')?.textContent ?? '',
        completed: row.querySelector<HTMLInputElement>('input[type=checkbox]')?.checked ?? false,
      })),
    );
  }

  async getTodoCount(): Promise<number> {
    const countText = await this.getText(this.todoCount);
    const match = countText.match(/\d+/);
    return match ? parseInt(match[0], 10) : 0;
  }

  async getActiveTodosCount(): Promise<number> {
    return this.getTodoCount();
  }

  async toggleTodo(todoTitle: string): Promise<void> {
    const row = this.page.locator(this.todoItem).filter({ hasText: todoTitle }).first();
    const checkbox = row.getByRole('checkbox');
    await checkbox.click();
    await row.locator('input:enabled').waitFor();
  }

  async deleteTodo(todoTitle: string): Promise<void> {
    const item = this.page.locator(this.todoItem).filter({ hasText: todoTitle }).first();
    const deleteBtn = item.locator('button.delete');
    await deleteBtn.click();
  }

  async editTodo(oldTitle: string, newTitle: string): Promise<void> {
    const item = this.page.locator(this.todoItem).filter({ hasText: oldTitle }).first();
    const editBtn = item.locator('button.edit');
    await editBtn.click();
    const input = item.locator('input.edit');
    await input.fill(newTitle);
    await input.press('Enter');
  }

  async filterAllTodos(): Promise<void> {
    await this.page.click(this.filterAll);
  }

  async filterActiveTodos(): Promise<void> {
    await this.page.click(this.filterActive);
  }

  async filterCompletedTodos(): Promise<void> {
    await this.page.click(this.filterCompleted);
  }

  async clearCompletedTodos(): Promise<void> {
    await this.page.click(this.clearCompleted);
  }

  async isTodoVisible(todoTitle: string): Promise<boolean> {
    const item = this.page.locator(this.todoItem).filter({ hasText: todoTitle });
    return item.first().isVisible();
  }

  async isEmptyStateVisible(): Promise<boolean> {
    return this.page.locator(this.emptyState).isVisible();
  }

  async waitForTodosLoaded(): Promise<void> {
    await this.page.locator(this.todoList).waitFor({ state: 'attached' });
  }

  async getVisibleTodos(): Promise<string[]> {
    return this.page.locator('.todo-item:visible span').allTextContents();
  }
}
