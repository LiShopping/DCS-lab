'use strict';
// Check local inputs first. Rebuild only into a new sibling of the original version.
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {execFileSync} = require('node:child_process');
const version = require('./version.json');
const html = '自进化干湿闭环装备.html';
function matches(file, expected) {
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) return false;
  return createHash('sha256').update(fs.readFileSync(file)).digest('hex') === expected;
}
function restore() {
  const [, , project, option] = process.argv;
  if (!project || !['--check','--restore'].includes(option)) {
    throw Error('用法：node restore.cjs <项目根目录> --check 或 --restore');
  }
  const root = fs.realpathSync(project);
  const item = relative => {
    const file = path.resolve(root, relative);
    if (!file.startsWith(root+path.sep)) throw Error('路径越界');
    return file;
  };
  const baseline = 'EZY_实验室焕新预演_06/回退基线/制作/';
  const current = '干湿闭环_滚动样片_v08/制作/';
  const sources = new Map();
  const missing = [];
  for (const [key,expected] of Object.entries(version.source)) {
    if (path.basename(key) !== key) throw Error('文件名无效');
    const files = [item(baseline+key),item(current+key)];
    const source = files.find(f=>matches(f,expected));
    if (source) sources.set(key,source);
    else missing.push(key);
  }
  for (const [key,expected] of Object.entries(version.localInputs)) {
    if (!matches(item(key),expected)) missing.push(key);
  }
  if (missing.length) throw Error('以下输入缺失或版本不符，未执行构建\n'+missing.join('\n'));
  console.log('已核对 v08 所有制作文件与外部素材');
  const currentOutput = item('干湿闭环_滚动样片_v08/'+html);
  if (matches(currentOutput,version.output.sha256)) console.log('现有网页与 v08 一致');
  else console.log('现有网页缺失或已变化，可从已核对的输入恢复 v08');
  if (option === '--check') return;
  const output = fs.mkdtempSync(item('v08_恢复_'));
  const dir = path.join(output,'制作');
  fs.mkdirSync(path.join(dir,'验收'),{recursive:true});
  for (const [name,file] of sources) fs.copyFileSync(file,path.join(dir,name),fs.constants.COPYFILE_EXCL);
  const run = execFileSync(process.execPath,[path.join(dir,'build.cjs')],{encoding:'utf8',cwd:dir});
  const result = path.join(output,html);
  if (JSON.parse(run).html !== version.output.sha256 || fs.statSync(result).size !== version.output.bytes ||
      !matches(result,version.output.sha256)) throw Error('恢复输出与 v08 校验值不符');
  console.log('已还原 v08，原版保持不变');
  console.log(result);
}
try { restore(); } catch(e) { console.error(e.message); process.exitCode=1; }
