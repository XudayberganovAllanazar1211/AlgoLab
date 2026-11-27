// Bundles Monaco locally (no CDN) and registers AlgoLab themes and completions.
import * as monaco from './monaco-core'
import EditorWorker from './editor.worker.js?worker'
import { loader } from '@monaco-editor/react'

self.MonacoEnvironment = { getWorker: () => new EditorWorker() }
loader.config({ monaco })

monaco.editor.defineTheme('algolab-light', {
  base: 'vs',
  inherit: true,
  rules: [],
  colors: { 'editor.background': '#ffffff', 'editorLineNumber.foreground': '#a0a8b8', 'editor.lineHighlightBackground': '#f4f6fa' },
})
monaco.editor.defineTheme('algolab-dark', {
  base: 'vs-dark',
  inherit: true,
  rules: [],
  colors: { 'editor.background': '#12151c', 'editorLineNumber.foreground': '#4b5366', 'editor.lineHighlightBackground': '#181c25' },
})

const { CompletionItemKind: K, CompletionItemInsertTextRule: R } = monaco.languages

const PY = {
  keywords: ['False', 'None', 'True', 'and', 'as', 'assert', 'break', 'class', 'continue', 'def', 'del', 'elif', 'else', 'except', 'finally', 'for', 'from', 'global', 'if', 'import', 'in', 'is', 'lambda', 'nonlocal', 'not', 'or', 'pass', 'raise', 'return', 'try', 'while', 'with', 'yield'],
  builtins: ['print', 'input', 'int', 'str', 'float', 'list', 'dict', 'set', 'tuple', 'range', 'len', 'sum', 'min', 'max', 'sorted', 'reversed', 'enumerate', 'zip', 'map', 'filter', 'abs', 'pow', 'divmod', 'any', 'all', 'ord', 'chr', 'bin', 'hex'],
  modules: ['sys', 'math', 'collections', 'heapq', 'bisect', 'itertools', 'functools'],
  snippets: [
    ['readints', 'Butun sonlar ro\'yxatini o\'qish', 'list(map(int, input().split()))'],
    ['fastio', 'Tez kiritish', 'import sys\ninput = sys.stdin.readline'],
    ['def', 'Funksiya', 'def ${1:name}(${2:args}):\n\t${3:pass}'],
    ['forr', 'range bo\'yicha sikl', 'for ${1:i} in range(${2:n}):\n\t${3:pass}'],
    ['main', 'main funksiyasi', 'def main():\n\t${1:pass}\n\n\nif __name__ == "__main__":\n\tmain()'],
  ],
}

const CPP = {
  keywords: ['int', 'long', 'double', 'char', 'bool', 'void', 'auto', 'const', 'unsigned', 'signed', 'struct', 'class', 'return', 'if', 'else', 'for', 'while', 'do', 'break', 'continue', 'switch', 'case', 'default', 'true', 'false', 'nullptr', 'using', 'namespace', 'template', 'typename', 'static', 'sizeof', 'operator'],
  builtins: ['vector', 'string', 'map', 'set', 'unordered_map', 'unordered_set', 'pair', 'queue', 'priority_queue', 'stack', 'deque', 'sort', 'reverse', 'min', 'max', 'swap', 'lower_bound', 'upper_bound', 'accumulate', 'cin', 'cout', 'endl', 'push_back', 'emplace_back', 'make_pair', 'size', 'begin', 'end', 'memset', 'printf', 'scanf'],
  modules: [],
  snippets: [
    ['inc', '#include', '#include <${1:bits/stdc++.h}>'],
    ['fori', 'for sikli', 'for (int ${1:i} = 0; ${1:i} < ${2:n}; ${1:i}++) {\n\t$0\n}'],
    ['fastio', 'Tez kiritish/chiqarish', 'ios::sync_with_stdio(false);\ncin.tie(nullptr);'],
    ['vi', 'vector<int>', 'vector<int> ${1:a}(${2:n});'],
    ['ll', 'long long', 'long long '],
  ],
}

function register(lang, spec) {
  monaco.languages.registerCompletionItemProvider(lang, {
    provideCompletionItems(model, position) {
      const word = model.getWordUntilPosition(position)
      const range = { startLineNumber: position.lineNumber, endLineNumber: position.lineNumber, startColumn: word.startColumn, endColumn: word.endColumn }
      const items = [
        ...spec.keywords.map((k) => ({ label: k, kind: K.Keyword, insertText: k, range })),
        ...spec.builtins.map((k) => ({ label: k, kind: K.Function, insertText: k, range })),
        ...spec.modules.map((k) => ({ label: k, kind: K.Module, insertText: k, range })),
        ...spec.snippets.map(([label, detail, text]) => ({ label, detail, kind: K.Snippet, insertText: text, insertTextRules: R.InsertAsSnippet, range })),
      ]
      return { suggestions: items }
    },
  })
}

register('python', PY)
register('cpp', CPP)

export default monaco
