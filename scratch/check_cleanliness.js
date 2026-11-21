const fs = require('fs');
const html = fs.readFileSync('pcb_design_v2.html', 'utf8');
let scriptContent = html.match(/<script>([\s\S]*?)<\/script>/)[1];
scriptContent += `
  globalThis.b1_backSolderLines = b1_backSolderLines;
  globalThis.renderBackSolder = renderBackSolder;
  globalThis.getCoordPos = getCoordPos;
`;

const mockElements = {};
function createMockElement(id = '') {
  return {
    id,
    innerHTML: '',
    style: {},
    classList: { add: () => { }, remove: () => { }, contains: () => false },
    addEventListener: () => { },
    setAttribute: () => { },
    getAttribute: () => null,
    appendChild: () => { },
    closest: () => null
  };
}
const mockDoc = {
  getElementById: (id) => {
    if (!mockElements[id]) mockElements[id] = createMockElement(id);
    return mockElements[id];
  },
  querySelector: () => createMockElement(),
  querySelectorAll: () => [],
  createElement: () => createMockElement()
};

const ctx = { document: mockDoc, window: { addEventListener: () => { } }, navigator: {} };
const vm = require('vm');
vm.createContext(ctx);
vm.runInContext(scriptContent, ctx);

const lines = ctx.b1_backSolderLines;
const unwantedLines = ['C52', 'H52', 'O52', 'T52', 'B54', 'N54', 'S54', 'C58', 'H58', 'O58', 'T58', 'B60', 'N60', 'S60', 'H64', 'O64'];
const foundLines = lines.filter(l => unwantedLines.includes(l.from) || unwantedLines.includes(l.to));
console.log('Unwanted lines found:', foundLines.length);
if (foundLines.length > 0) {
  console.log('Lines:', foundLines.map(l => l.desc));
}

ctx.renderBackSolder();
const backHtml = mockDoc.getElementById('b1_backSolderLayer').innerHTML;
const hasQ26 = backHtml.includes('data-coord="Q26"');
const hasF62 = backHtml.includes('data-coord="F62"');
const hasP64 = backHtml.includes('data-coord="P64"');
console.log('Solder mound Q26 present:', hasQ26 ? 'YES' : 'NO');
console.log('Solder mound F62 present:', hasF62 ? 'YES' : 'NO');
console.log('Solder mound P64 present:', hasP64 ? 'YES' : 'NO');

const unwantedMounds = ['C51', 'E51', 'H51', 'J51', 'M51', 'O51', 'R51', 'T51', 'C55', 'E55', 'M55', 'O55', 'R55', 'T55', 'C58', 'D58', 'H58', 'I58', 'R58', 'T58', 'H64', 'I64', 'O64'];
const foundMounds = unwantedMounds.filter(c => backHtml.includes(`data-coord="${c}"`));
console.log('Unwanted mounds found in removed button areas:', foundMounds.length);
if (foundMounds.length > 0) {
  console.log('Mounds:', foundMounds);
}

if (foundLines.length === 0 && foundMounds.length === 0) {
  console.log('\n>>> CLEANUP 100% VERIFIED: ZERO UNWANTED LINES & SOLDER MOUNDS! <<<');
} else {
  console.error('\n>>> CLEANUP INCOMPLETE <<<');
  process.exit(1);
}
