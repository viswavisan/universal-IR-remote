const fs = require('fs');
const html = fs.readFileSync('pcb_design_v2.html', 'utf8');

// Extract JS from script tag
let scriptContent = html.match(/<script>([\s\S]*?)<\/script>/)[1];

scriptContent += `
  globalThis.BUTTON_COL_OVERRIDES = BUTTON_COL_OVERRIDES;
  globalThis.REMOVED_BUTTONS = REMOVED_BUTTONS;
  globalThis.b1_backSolderLines = b1_backSolderLines;
  globalThis.b1_frontRowWires = b1_frontRowWires;
  globalThis.getCoordPos = getCoordPos;
  globalThis.renderComponents = renderComponents;
  globalThis.renderBackSolder = renderBackSolder;
`;

// Set up mock DOM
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
  querySelector: (sel) => createMockElement(),
  querySelectorAll: (sel) => [],
  createElement: (tag) => createMockElement(),
  body: { classList: { add: () => { }, remove: () => { } } }
};

const context = {
  document: mockDoc,
  window: { addEventListener: () => { } },
  navigator: { clipboard: { writeText: () => Promise.resolve() } },
  console: console,
  setTimeout: () => { },
  setInterval: () => { }
};

const vm = require('vm');
vm.createContext(context);
vm.runInContext(scriptContent, context);

console.log('--- Testing pcb_design_v2.html ---');

// Check BUTTON_COL_OVERRIDES
const overrides = context.BUTTON_COL_OVERRIDES;
console.log('Button 50 override:', overrides[50]);
console.log('Button 53 override:', overrides[53]);
console.log('Button 54 override:', overrides[54]);
console.log('Button 55 override:', overrides[55]);

if (overrides[50].top === 52 && overrides[50].bottom === 53 &&
  overrides[53].top === 56 && overrides[53].bottom === 57 &&
  overrides[54].top === 56 && overrides[54].bottom === 57 &&
  overrides[55].top === 56 && overrides[55].bottom === 57) {
  console.log('PASS: All Set 7 button overrides (50, 53, 54, 55) have correct row bounds!');
} else {
  console.error('FAIL: Override rows mismatch');
}

// Check front row wires
const frontWires = context.b1_frontRowWires;
const hasC56T56 = frontWires.some(w => w.row === 56 && w.fromCol === 'C' && w.toCol === 'T');
const hasG54O54 = frontWires.some(w => w.row === 54 && w.fromCol === 'G' && w.toCol === 'O');
console.log('Front wire C56-T56 removed:', !hasC56T56 ? 'YES' : 'STILL PRESENT');
console.log('Front wire G54-O54 added:', hasG54O54 ? 'YES' : 'MISSING');

// Check b1_backSolderLines
const lines = context.b1_backSolderLines;
const tap50 = lines.find(l => l.from === 'G52' && l.to === 'J52');
const tap53 = lines.find(l => l.from === 'D57' && l.to === 'E57');
const tap54 = lines.find(l => l.from === 'I57' && l.to === 'J57');
const tap55 = lines.find(l => l.from === 'O57' && l.to === 'P57');
const rowJumper50 = lines.find(l => l.from === 'J53' && l.to === 'J56');

console.log('Tap 50 (G52->J52) removed:', !tap50 ? 'YES' : 'STILL PRESENT');
console.log('Tap 53 (D57->E57):', tap53 ? 'OK' : 'MISSING');
console.log('Tap 54 (I57->J57):', tap54 ? 'OK' : 'MISSING');
console.log('Tap 55 (O57->P57):', tap55 ? 'OK' : 'MISSING');
console.log('Row Jumper 50 (J53->J56):', rowJumper50 ? 'OK' : 'MISSING');

// Check rendered components
context.renderComponents();
const compHtml = mockDoc.getElementById('b1_componentLayer').innerHTML;
const btnMatches = [...compHtml.matchAll(/data-btn="(\d+)"/g)].map(m => parseInt(m[1]));
console.log('Total rendered buttons:', btnMatches.length);

// Verify coordinates of 53, 54, 55
function checkBtnCoords(num, leftCol, rightCol, topRow, botRow) {
  const pL_top = context.getCoordPos(leftCol, topRow);
  const pR_top = context.getCoordPos(rightCol, topRow);
  const pL_bot = context.getCoordPos(leftCol, botRow);
  const pR_bot = context.getCoordPos(rightCol, botRow);
  const snippet = compHtml.split(`data-btn="${num}"`)[1].split('</g>')[0];
  const c1 = snippet.includes(`cx="${pL_top.x}" cy="${pL_top.y}"`);
  const c2 = snippet.includes(`cx="${pR_top.x}" cy="${pR_top.y}"`);
  const c3 = snippet.includes(`cx="${pL_bot.x}" cy="${pL_bot.y}"`);
  const c4 = snippet.includes(`cx="${pR_bot.x}" cy="${pR_bot.y}"`);
  const ok = c1 && c2 && c3 && c4;
  console.log(`Button ${num} (${leftCol}..${rightCol}, rows ${topRow}..${botRow}):`, ok ? 'CORRECT' : 'FAILED');
  return ok;
}

const b50Ok = checkBtnCoords(50, 'J', 'L', 52, 53);
const b53Ok = checkBtnCoords(53, 'E', 'G', 56, 57);
const b54Ok = checkBtnCoords(54, 'J', 'L', 56, 57);
const b55Ok = checkBtnCoords(55, 'O', 'Q', 56, 57);

// Check back solder mounds
context.renderBackSolder();
const backHtml = mockDoc.getElementById('b1_backSolderLayer').innerHTML;
const moundsOk = ['D57', 'I57', 'P57', 'E56', 'J56', 'O56'].every(c => backHtml.includes(`data-coord="${c}"`));
console.log('Back solder mounds (D57, I57, P57, E56, J56, O56):', moundsOk ? 'ALL PRESENT' : 'SOME MISSING');

if (btnMatches.length === 51 && !hasC56T56 && hasG54O54 && !tap50 && tap53 && tap54 && tap55 && rowJumper50 && b50Ok && b53Ok && b54Ok && b55Ok && moundsOk) {
  console.log('\n>>> ALL 51-BUTTON MATRIX & D-PAD VERIFICATIONS PASSED SUCCESSFULLY! <<<');
} else {
  console.error('\n>>> SOME VERIFICATION CHECKS FAILED! <<<');
}
