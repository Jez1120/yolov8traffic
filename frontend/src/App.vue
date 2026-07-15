<template>
  <div id="app">
    <router-view />
  </div>
</template>

<script setup>
</script>

<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  /* Core palette */
  --bg-primary: #0a0e1a;
  --bg-secondary: #111827;
  --bg-card: #1a1f2e;
  --bg-card-hover: #1e2538;
  --bg-elevated: #242b3d;
  --bg-input: #0f1420;

  /* Borders */
  --border-primary: rgba(255, 255, 255, 0.06);
  --border-secondary: rgba(255, 255, 255, 0.1);
  --border-accent: rgba(99, 102, 241, 0.3);

  /* Text */
  --text-primary: #f1f5f9;
  --text-secondary: #94a3b8;
  --text-tertiary: #64748b;
  --text-accent: #818cf8;

  /* Accent colors */
  --accent-primary: #6366f1;
  --accent-primary-light: #818cf8;
  --accent-success: #22c55e;
  --accent-warning: #f59e0b;
  --accent-danger: #ef4444;
  --accent-info: #3b82f6;

  /* Gradients */
  --gradient-primary: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
  --gradient-success: linear-gradient(135deg, #22c55e 0%, #10b981 100%);
  --gradient-danger: linear-gradient(135deg, #ef4444 0%, #f97316 100%);
  --gradient-warning: linear-gradient(135deg, #f59e0b 0%, #eab308 100%);
  --gradient-info: linear-gradient(135deg, #3b82f6 0%, #6366f1 100%);

  /* Glow effects */
  --glow-primary: 0 0 20px rgba(99, 102, 241, 0.15);
  --glow-success: 0 0 20px rgba(34, 197, 94, 0.15);
  --glow-danger: 0 0 20px rgba(239, 68, 68, 0.15);

  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 4px 12px rgba(0, 0, 0, 0.4);
  --shadow-lg: 0 8px 24px rgba(0, 0, 0, 0.5);

  /* Radius */
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;
  --radius-xl: 20px;

  /* Transitions */
  --transition-fast: 150ms cubic-bezier(0.4, 0, 0.2, 1);
  --transition-normal: 250ms cubic-bezier(0.4, 0, 0.2, 1);
  --transition-slow: 350ms cubic-bezier(0.4, 0, 0.2, 1);
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  width: 100%;
  height: 100%;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  background: var(--bg-primary);
  color: var(--text-primary);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Scrollbar */
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.1);
  border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.2);
}

/* Element Plus dark overrides */
.el-card {
  --el-card-bg-color: var(--bg-card) !important;
  --el-card-border-color: var(--border-primary) !important;
  border-radius: var(--radius-md) !important;
  box-shadow: var(--shadow-sm) !important;
  border: 1px solid var(--border-primary) !important;
}

.el-card__header {
  border-bottom: 1px solid var(--border-primary) !important;
  color: var(--text-primary) !important;
  padding: 16px 20px !important;
}

.el-card__body {
  color: var(--text-secondary) !important;
}

.el-table {
  --el-table-bg-color: transparent !important;
  --el-table-tr-bg-color: transparent !important;
  --el-table-header-bg-color: var(--bg-elevated) !important;
  --el-table-row-hover-bg-color: var(--bg-card-hover) !important;
  --el-table-border-color: var(--border-primary) !important;
  --el-table-text-color: var(--text-secondary) !important;
  --el-table-header-text-color: var(--text-primary) !important;
  font-size: 13px !important;
}

.el-table th.el-table__cell {
  font-weight: 500 !important;
  font-size: 12px !important;
  text-transform: uppercase !important;
  letter-spacing: 0.5px !important;
}

.el-button--primary {
  --el-button-bg-color: var(--accent-primary) !important;
  --el-button-border-color: var(--accent-primary) !important;
  border-radius: var(--radius-sm) !important;
  font-weight: 500 !important;
}

.el-button--success {
  --el-button-bg-color: var(--accent-success) !important;
  --el-button-border-color: var(--accent-success) !important;
  border-radius: var(--radius-sm) !important;
}

.el-button--danger {
  --el-button-bg-color: var(--accent-danger) !important;
  --el-button-border-color: var(--accent-danger) !important;
  border-radius: var(--radius-sm) !important;
}

.el-button--warning {
  --el-button-bg-color: var(--accent-warning) !important;
  --el-button-border-color: var(--accent-warning) !important;
  border-radius: var(--radius-sm) !important;
}

.el-tag {
  border-radius: var(--radius-sm) !important;
  font-size: 12px !important;
  font-weight: 500 !important;
}

.el-input__wrapper {
  background: var(--bg-input) !important;
  border: 1px solid var(--border-secondary) !important;
  border-radius: var(--radius-sm) !important;
  box-shadow: none !important;
  color: var(--text-primary) !important;
}

.el-input__wrapper:hover {
  border-color: var(--accent-primary) !important;
}

.el-input__wrapper.is-focus {
  border-color: var(--accent-primary) !important;
  box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.15) !important;
}

.el-input__inner {
  color: var(--text-primary) !important;
}

.el-input__inner::placeholder {
  color: var(--text-tertiary) !important;
}

.el-select .el-input__wrapper {
  background: var(--bg-input) !important;
}

.el-dialog {
  --el-dialog-bg-color: var(--bg-card) !important;
  border: 1px solid var(--border-secondary) !important;
  border-radius: var(--radius-lg) !important;
  box-shadow: var(--shadow-lg) !important;
}

.el-dialog__header {
  border-bottom: 1px solid var(--border-primary) !important;
  padding: 20px 24px !important;
}

.el-dialog__title {
  color: var(--text-primary) !important;
  font-weight: 600 !important;
}

.el-dialog__body {
  color: var(--text-secondary) !important;
  padding: 24px !important;
}

.el-form-item__label {
  color: var(--text-secondary) !important;
  font-weight: 500 !important;
  font-size: 13px !important;
}

.el-descriptions__label {
  color: var(--text-tertiary) !important;
  background: var(--bg-elevated) !important;
}

.el-descriptions__content {
  color: var(--text-primary) !important;
  background: var(--bg-card) !important;
}

.el-descriptions__cell {
  border-color: var(--border-primary) !important;
}

.el-divider {
  border-color: var(--border-primary) !important;
}

.el-statistic__head {
  color: var(--text-tertiary) !important;
  font-size: 12px !important;
  font-weight: 500 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.5px !important;
}

.el-statistic__number {
  color: var(--text-primary) !important;
  font-weight: 600 !important;
  font-family: 'JetBrains Mono', monospace !important;
}

.el-progress__text {
  color: var(--text-secondary) !important;
  font-family: 'JetBrains Mono', monospace !important;
}

.el-tabs__item {
  color: var(--text-tertiary) !important;
}

.el-tabs__item.is-active {
  color: var(--accent-primary-light) !important;
}

.el-tabs__active-bar {
  background-color: var(--accent-primary) !important;
}

.el-tabs__nav-wrap::after {
  background-color: var(--border-primary) !important;
}

.el-badge__content {
  border: none !important;
}

.el-message-box {
  --el-messagebox-title-color: var(--text-primary) !important;
  --el-messagebox-content-color: var(--text-secondary) !important;
  background: var(--bg-card) !important;
  border: 1px solid var(--border-secondary) !important;
  border-radius: var(--radius-lg) !important;
}

.el-overlay {
  background-color: rgba(0, 0, 0, 0.6) !important;
  backdrop-filter: blur(4px) !important;
}

.el-empty__description p {
  color: var(--text-tertiary) !important;
}

.el-date-editor {
  --el-date-editor-datetimerange-width: 380px !important;
}

.el-picker-panel {
  background: var(--bg-card) !important;
  border: 1px solid var(--border-secondary) !important;
  color: var(--text-primary) !important;
}

.el-switch.is-checked .el-switch__core {
  background-color: var(--accent-primary) !important;
  border-color: var(--accent-primary) !important;
}
</style>
