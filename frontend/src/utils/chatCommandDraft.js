export function prepareCommandDraft(command, options = {}) {
  return {
    nextInput: typeof command === 'string' ? command : '',
    shouldSend: false,
    shouldClosePanel: Boolean(options.closePanel)
  }
}

export function prepareQuickOptionDraft(command) {
  return prepareCommandDraft(command)
}
