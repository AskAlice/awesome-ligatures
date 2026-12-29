// The browser shapes one unbroken text run. These controls edit the text,
// choose native OpenType features, and fit the result to its space.
(() => {
  const examples = @@EXAMPLES@@;
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const strip = value => value.startsWith('[') && value.endsWith(']') ? value.slice(1,-1) : value;
  const set = (button, active) => button.setAttribute('aria-pressed', String(active));
  const pressed = button => button?.getAttribute('aria-pressed') === 'true';

  function validate(id, raw) {
    if (id === 'ridgeline') return /^\d{2,48}$/.test(raw) ? '' : 'Use 2 to 48 digits, from 0 to 9.';
    if (id === 'roseglass') return /^[a-z]{1,12}$/i.test(raw) ? '' : 'Use 1 to 12 letters, A to Z, with no spaces.';
    if (id === 'parallax') {
      if (!/^[a-z]{1,8}\|[a-z]{1,8}$/i.test(raw)) return 'Join two words of 1–8 letters with |.';
      return raw.indexOf('|')*2+1 === raw.length ? '' : 'Both words need the same number of letters.';
    }
    if (id === 'clockwork') {
      return /^(?:1[2-9]|[23]\d|4[0-8])(?:>(?:1[2-9]|[23]\d|4[0-8])){1,5}$/.test(raw)
        ? '' : 'Join 2 to 6 tooth counts with >. Each count must be 12 to 48.';
    }
    const rows = raw.split('/');
    if (id === 'delta') {
      if (rows.length<2 || rows.length>9 || !rows.every(r=>/^\d{2,9}$/.test(r)))
        return 'Use 2–9 rows of 2–9 digits each. A slash starts a row.';
      return rows.every(r=>r.length===rows[0].length) ? '' : 'Give each row the same number of digits.';
    }
    if (!/^[se.#/]+$/i.test(raw)) return 'Use S, E, dots and #. Put / between rows.';
    if (!rows[0].length || rows.some(r => r.length !== rows[0].length)) return 'Each row needs the same number of squares.';
    if (rows.length > 9 || rows[0].length > 9) return 'Use up to 9 rows and 9 columns.';
    if ((raw.match(/s/ig)||[]).length !== 1 || (raw.match(/e/ig)||[]).length !== 1) return 'Include one start (S) and one exit (E).';
    return '';
  }

  // Bounding boxes in font units, including the plinth in isometric view.
  function bounds(id, raw, plan, second) {
    if (id === 'ridgeline') return {w:264*(raw.length-1)+6,h:1000,c:500};
    if (id === 'roseglass') return {w:1000,h:1000,c:500};
    if (id === 'parallax') {
      const n = raw.indexOf('|');
      return plan || second ? {w:(6*n+2)*30,h:300,c:500} : {w:48*(17+6*n),h:598+48*n,c:500};
    }
    if (id === 'clockwork') return {w:96+16*raw.split('>').reduce((sum,n)=>sum+Number(n),0),h:1000,c:500};
    const rows = raw.split('/'), w = rows[0].length, h = rows.length;
    if (id === 'delta') return {w:90*(w+1)+92,h:90*(h+1)+92,c:500};
    if (plan) return {w:100*w+72,h:100*h+72,c:500};
    return {w:52*(w+h)+65,h:30*(w+h)+88,c:522};
  }

  async function printImage(art, box, family, palette, settings, word) {
    // SVG text preserves both the palette and the stylistic sets that
    // CanvasRenderingContext2D.font cannot select. Only rasterise at export.
    const rules = Array.from(document.styleSheets).flatMap(sheet => {
      try { return Array.from(sheet.cssRules); } catch { return []; }
    });
    const face = rules.find(r => r.type === CSSRule.FONT_FACE_RULE &&
      r.style.getPropertyValue('font-family').replace(/['"]/g,'') === family);
    if (!face) throw new Error('The embedded face was not found');
    const font = face.style.getPropertyValue('src');
    const x = ['Ariadne','Delta'].includes(family) ? 500-box.w/2 : 0;
    const axis = art.style.fontVariationSettings || 'normal';
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+[x,box.c-box.h/2,box.w,box.h].join(' ')+'" width="'+box.w+'" height="'+box.h+'">'+
      '<style>@font-face{font-family:Plate;src:'+font+'} @font-palette-values --chosen{font-family:Plate;base-palette:'+palette+'}'+
      'text{font-family:Plate;font-size:1000px;font-palette:--chosen;font-feature-settings:'+settings+';font-variation-settings:'+axis+'}</style>'+
      '<text x="0" y="850">'+art.textContent+'</text></svg>';
    const url = URL.createObjectURL(new Blob([svg],{type:'image/svg+xml;charset=utf-8'}));
    try {
      const image = new Image();
      image.src = url;
      await image.decode();
      const factor = 2400/Math.max(box.w,box.h);
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(box.w*factor);
      canvas.height = Math.round(box.h*factor);
      canvas.getContext('2d').drawImage(image,0,0,canvas.width,canvas.height);
      const blob = await new Promise(resolve => canvas.toBlob(resolve));
      if (!blob) throw new Error('The browser did not write a PNG');
      const link = document.createElement('a');
      link.download = family+(word.includes('/')?'':'-'+word.replace(/[|>]/g,'-'))+'.png';
      link.href = URL.createObjectURL(blob);
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),10000);
    } finally { URL.revokeObjectURL(url); }
  }

  for (const [family, samples] of Object.entries(examples)) {
    const id = family.toLowerCase(), root = document.getElementById(id);
    const get = selector => root.querySelector(selector);
    const stage = get('.sheet'), art = get('.type'), input = get('.entry :is(input, textarea)');
    const description = art.getAttribute('aria-label');
    const message = get('.message'), status = get('.status'), save = get('[data-action=png]');
    const first = get('[data-feature=ss01]'), second = get('[data-feature=ss02]');
    const swatches = [...root.querySelectorAll('[data-palette]')];
    const presets = [...root.querySelectorAll('[data-example]')];
    const drive = get('[data-action=drive]'), turn = get('#turn');
    let palette = 0, sample = 0, raw, box, settings, timer, drag;
    function say(msg) {
      clearTimeout(timer);
      status.textContent = msg;
      timer = setTimeout(() => {status.textContent='';}, 3200);
    }
    function fit() {
      if (art.hidden || !box) return;
      const size = Math.min(stage.clientWidth*1000/box.w, stage.clientHeight*1000/box.h);
      art.style.fontSize = size+'px';
      art.style.marginTop = (500-box.c)*size/1000+'px';
    }
    function update() {
      raw = strip(input.value.trim());
      if (input.tagName === 'TEXTAREA') raw = raw.replace(/\r?\n/g,'/');
      const error = validate(id, raw);
      message.hidden = !error;
      message.textContent = error;
      input.setAttribute('aria-invalid',String(!!error));
      art.hidden = !!error;
      if (save) save.disabled = !!error;
      get('[data-action=copy]').disabled = !!error;
      for (const b of presets) set(b,'['+raw+']' === samples[b.dataset.example]);
      if (drive) {
        drive.disabled = turn.disabled = !!error;
        if (error && pressed(drive)) stopDrive();
      }
      if (error) return;
      settings = '"liga" 1, "ss01" '+Number(pressed(first))+', "ss02" '+Number(pressed(second));
      art.style.fontFeatureSettings = settings;
      art.style.fontPalette = '--'+id+palette;
      art.textContent = '['+raw+']';
      art.setAttribute('aria-label',description+' '+art.textContent);
      box = bounds(id,raw,pressed(first),pressed(second));
      fit();
    }
    function put(s) {
      input.value = s;
      update();
    }
    get('[data-action=next]').onclick = () => {
      sample = (sample+1)%samples.length;
      put(samples[sample]);
    };
    for (const b of presets) b.onclick = () => {
      sample = Number(b.dataset.example);
      put(samples[sample]);
    };
    get('[data-action=copy]').onclick = async () => {
      const value = art.textContent;
      try {
        await navigator.clipboard.writeText(value);
        say('Copied '+value);
      } catch {
        input.value = value;
        input.select();
        say(document.execCommand('copy') ? 'Copied '+value : 'Text selected. Use your usual copy shortcut.');
      }
    };
    if (save) save.onclick = async () => {
      save.disabled = true;
      try { await printImage(art,box,family,palette,settings,raw); }
      catch { say('PNG export failed in this browser. Try the offline specimen in Chrome.'); }
      finally { save.disabled = art.hidden; }
    };
    for (const b of [first,second]) if (b) b.onclick = () => {
      if (id === 'parallax' || id === 'delta') set(b===first ? second : first,false);
      set(b,!pressed(b));
      update();
    };
    for (const b of swatches) b.onclick = () => {
      palette = Number(b.dataset.palette);
      for (const s of swatches) set(s,b===s);
      update();
    };
    input.oninput = update;
    input.onblur = () => { if (!art.hidden) input.value = art.textContent; };
    input.onkeydown = e => {
      if (e.key === 'Escape') put(samples[sample]);
      if (e.key === 'Enter' && input.tagName !== 'TEXTAREA') input.blur();
    };
    // Tooth travel is the only animation input. Each rim's gearing,
    // rotation centre and direction live in the font's COLRv1 table.
    let animation = 0;
    function stopDrive() {
      cancelAnimationFrame(animation);
      set(drive,false);
      drive.textContent = 'Play';
    }
    if (turn) {
      const travel = () => {
        const n = turn.valueAsNumber;
        art.style.fontVariationSettings = '"TURN" '+n;
        const shown = Number(n.toFixed(1));
        const label = shown+(shown===1?' tooth':' teeth');
        get('output').value = label;
        turn.setAttribute('aria-valuetext',label);
      };
      turn.oninput = () => { stopDrive(); travel(); };
      drive.onclick = () => {
        if (pressed(drive)) { stopDrive(); return; }
        if (turn.valueAsNumber >= Number(turn.max)) turn.value = turn.min;
        set(drive,true);
        drive.textContent = 'Pause';
        const start = performance.now(), initial = turn.valueAsNumber;
        function step(now) {
          turn.valueAsNumber = initial + Math.max(0,now-start)/600;
          travel();
          if (turn.valueAsNumber >= Number(turn.max)) stopDrive();
          else animation = requestAnimationFrame(step);
        }
        animation = requestAnimationFrame(step);
      };
      travel();
    }
    if (id === 'delta') art.onclick = e => {
      const rect = art.getBoundingClientRect(), rows = raw.split('/');
      const w = rows[0].length, h = rows.length;
      const col = Math.round((w-1)/2+((e.clientX-rect.left)/rect.width-.5)*1000/90);
      const row = Math.round((h-1)/2+((e.clientY-rect.top)/rect.height-.5)*1000/90);
      if (col<0 || row<0 || col>=w || row>=h) return;
      const i = row*(w+1)+col;
      const z = (Number(raw[i])+(e.shiftKey?9:1))%10;
      put('['+raw.slice(0,i)+z+raw.slice(i+1)+']');
      say('Row '+(row+1)+', column '+(col+1)+' now has height '+z+'.');
    };
    // The inverse projection is used only for hit testing. Clicking a tile
    // edits one character. The font alone decides if a path still exists.
    if (id === 'ariadne') art.onclick = e => {
      const rect = art.getBoundingClientRect();
      const x = ((e.clientX-rect.left)/rect.width-.5)*1000;
      const y = ((e.clientY-rect.top)/rect.height-.5)*1000;
      const rows = raw.split('/'), w = rows[0].length, h = rows.length;
      let col = Math.round((w-1)/2+(pressed(first) ? x/100 : y/60+x/104));
      let row = Math.round((h-1)/2+(pressed(first) ? y/100 : y/60-x/104));
      // Raised blocks cover a little of the tile behind them. Hit-test
      // their caps and sides in reverse paint order before testing the floor.
      if (!pressed(first)) {
        blocks: for (let j=h-1; j>=0; j--) for (let i=w-1; i>=0; i--) {
          if (rows[j][i] !== '#') continue;
          const dx=i-(w-1)/2, dy=j-(h-1)/2;
          const u=x-52*(dx-dy), v=y-30*(dx+dy);
          if (Math.abs(u)/52+Math.max(0,v,-26-v)/30 <= .96) {
            row=j; col=i; break blocks;
          }
        }
      }
      if (row < 0 || col < 0 || row >= h || col >= w) return;
      const i = row*(w+1)+col;
      if (/[se]/i.test(raw[i])) { say('Edit S or E in the text to move it.'); return; }
      put('['+raw.slice(0,i)+(raw[i]==='#'?'.':'#')+raw.slice(i+1)+']');
    };
    if (id === 'ridgeline') {
      const draw = e => {
        const rect = art.getBoundingClientRect();
        const n = raw.length;
        const at = clamp(Math.round((e.clientX-rect.left)*(n-1)/rect.width),0,n-1);
        const z = clamp(Math.round(((rect.bottom-e.clientY)*1000/rect.height-437)/43),0,9);
        const next = raw.split('');
        if (drag && drag.at !== at) {
          for (let j=Math.min(drag.at,at)+1; j<Math.max(drag.at,at); j++)
            next[j] = Math.round(drag.z+(z-drag.z)*(j-drag.at)/(at-drag.at));
        }
        next[at] = z;
        drag = {at,z};
        put('['+next.join('')+']');
      };
      art.onpointerdown = e => {
        if (!e.isPrimary || e.button !== 0) return;
        art.setPointerCapture(e.pointerId);
        draw(e);
      };
      art.onpointermove = e => { if (drag && art.hasPointerCapture(e.pointerId)) draw(e); };
      art.onlostpointercapture = () => {drag=null;};
    }
    new ResizeObserver(fit).observe(stage);
    update();
    document.fonts.load('100px '+family).then(fit, () => say('This browser could not load '+family+'.'));
  }
})();
