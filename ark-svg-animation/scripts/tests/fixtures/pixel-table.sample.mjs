// 測試用的假像素外觀表（zombiegen.js 格式；色盤是程式算出來的假色，不是任何遊戲的外觀）——
// 只為了讓 humanoid 每條畫法分支（爬行、條紋、雙電鑽、輪盤、帽子 4 種、屍王…）在技能內就能測，不依賴使用方檔案。
const hex = (i) => '#' + [i * 37, i * 71 + 40, i * 113 + 90].map((v) => (v % 200 + 40).toString(16).padStart(2, '0')).join('');
const ZOMBIE_PAL = [null, ...Array.from({ length: 40 }, (_, i) => hex(i + 1))];
const SIZES = { small: { w: 18, h: 24 }, medium: { w: 24, h: 30 }, large: { w: 34, h: 40 }, special: { w: 26, h: 32 }, xl: { w: 30, h: 36 }, boss: { w: 48, h: 56 } };
const ZOMBIES = [
  { type: 901, name: '甲', cls: 'small', skin: 11, shirt: 17, pants: 19, hair: 18, backpack: 4, collar: 2 },
  { type: 902, name: '乙', cls: 'small', pose: 'crawl', skin: 12, shirt: 26, pants: 18, hair: 3 },
  { type: 903, name: '丙', cls: 'small', child: true, skin: 13, shirt: 7, stripe: 4, pants: 20, hair: 17 },
  { type: 904, name: '丁', cls: 'small', hunch: true, cane: true, skin: 12, shirt: 24, pants: 17, hair: 25, tie: 4 },
  { type: 905, name: '戊', cls: 'small', pose: 'run', skin: 11, shirt: 6, pants: 3, hair: 18, band: 20 },
  { type: 906, name: '己', cls: 'small', skin: 14, shirt: 9, pants: 9, hat: { color: 9, kind: 'cap' }, mop: true },
  { type: 911, name: '庚', cls: 'medium', build: 'fat', skin: 14, shirt: 23, pants: 20, hair: 17, dress: true, hat: { color: 2, kind: 'nurse', band: 23 } },
  { type: 912, name: '辛', cls: 'medium', skin: 12, shirt: 19, pants: 19, hat: { color: 19, kind: 'cap', badge: 28 }, belt: 3 },
  { type: 913, name: '壬', cls: 'medium', skin: 11, shirt: 26, vest: 6, pants: 20, hat: { color: 7, kind: 'helmet' } },
  { type: 914, name: '癸', cls: 'medium', skin: 11, shirt: 8, camo: 10, pants: 8, hat: { color: 10, kind: 'helmet' }, stripes: 7 },
  { type: 921, name: '子', cls: 'large', build: 'huge', skin: 12, shirt: 25, tank: true, pants: 20 },
  { type: 922, name: '丑', cls: 'large', build: 'huge', skin: 13, shirt: 27, armor: 26, pants: 27, hat: { color: 26, kind: 'visor' } },
  { type: 923, name: '寅', cls: 'large', build: 'fat', skin: 14, shirt: 17, apron: 25, pants: 18, cleaver: true, hair: 3 },
  { type: 924, name: '卯', cls: 'large', build: 'huge', skin: 22, shirt: 27, pants: 18, mutant: true },
  { type: 931, name: '辰', cls: 'special', skin: 11, shirt: 8, pants: 27, special: 'bomb', hair: 3 },
  { type: 932, name: '巳', cls: 'special', skin: 13, shirt: 20, pants: 19, special: 'electric', hair: 2 },
  { type: 933, name: '午', cls: 'special', skin: 12, shirt: 6, pants: 27, special: 'drill', hat: { color: 7, kind: 'helmet' } },
  { type: 934, name: '未', cls: 'xl', build: 'fat', skin: 14, shirt: 6, stripes: 3, pants: 27, special: 'drill2', hat: { color: 7, kind: 'helmet' } },
  { type: 935, name: '申', cls: 'special', skin: 11, shirt: 10, pants: 8, special: 'flash', hat: { color: 8, kind: 'helmet' } },
  { type: 936, name: '酉', cls: 'special', skin: 12, shirt: 4, pants: 3, special: 'flag', band: 4, hair: 3 },
  { type: 937, name: '戌', cls: 'special', skin: 14, shirt: 22, pants: 19, special: 'wheel', hair: 28 },
];
const BOSS = { type: 950, name: '亥', cls: 'boss' };
export default { ZOMBIE_PAL, ZOMBIES, BOSS, SIZES };
