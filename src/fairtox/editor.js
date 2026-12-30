// The editor of `fairtox edit`, on this computer only. On the Network view, the dot under the pointer shows a handle;
// a line drawn from it to another dot (edgehandles, an extension of Cytoscape.js) offers on letting go the labels the
// dataset's check allows for the pair, and a click on one saves the relation. The line stays only once the server has
// written it; a line left without a label goes on Escape or a click elsewhere, and Ctrl+Z or Cmd+Z takes the last
// saved relation back.
(() => {
  const style = document.createElement('style');
  style.textContent = `
    #eh-handle { position: fixed; z-index: 4; width: 12px; height: 12px; margin: -6px 0 0 -6px; box-sizing: border-box;
      border: 1.5px solid var(--ink); border-radius: 50%; background: var(--bg); cursor: crosshair; }
    #eh-handle:hover { background: var(--ink); }
    #eh-menu { position: fixed; z-index: 4; display: flex; flex-direction: column; align-items: stretch; gap: 4px;
      padding: 6px; background: var(--bg); border: 1px solid var(--grid); border-radius: 8px;
      box-shadow: 0 2px 10px rgb(0 0 0 / .12); }
    #eh-handle[hidden], #eh-menu[hidden] { display: none; }`;
  const handle = Object.assign(document.createElement('div'), {id: 'eh-handle', hidden: true});
  const menu = Object.assign(document.createElement('div'), {id: 'eh-menu', hidden: true});
  menu.setAttribute('role', 'menu');
  menu.setAttribute('aria-label', 'Relation');
  document.head.append(style);
  document.body.append(handle, menu);

  // the labels are FAIRsharing's and are saved as they are; the menu says each in plain words, read along the arrow:
  // "AOP-Wiki follows ISA"
  const SAY = {implements: 'follows', extends: 'builds on', profiles: 'tailors', recommends: 'recommends',
    deprecates: 'replaces', related_to: 'is related to'};
  let graph = null, eh = null, on = null, wait = 0, up = null, open = null;
  const saved = [];
  const hide = () => { handle.hidden = true; };
  const place = n => {
    const box = net.getBoundingClientRect(), p = n.renderedPosition(), r = n.renderedOuterWidth() / 2 * Math.SQRT1_2;
    Object.assign(handle.style, {left: `${box.left + p.x + r}px`, top: `${box.top + p.y - r}px`});
    handle.hidden = false;
    on = n;
  };
  const shut = () => {
    if (!open) return;
    menu.hidden = true;
    open.remove();
    open = null;
  };
  async function save(label, edge) {
    menu.hidden = true;
    open = null;
    const r = await fetch('relation', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({subject: edge.source().id(), hadRole: label, target: edge.target().id()})});
    if (!r.ok) {   // not saved: the line goes, and the console says why
      console.warn('Relation not saved:', (await r.json().catch(() => ({}))).problem || r.status);
      return edge.remove();
    }
    edge.removeClass('eh-new').addClass('eh-saved');
    saved.push(edge);
  }
  async function undo() {
    if (!saved.length) return;
    if ((await fetch('undo', {method: 'POST'})).ok) saved.pop().remove();
  }

  handle.addEventListener('pointerenter', () => clearTimeout(wait));
  handle.addEventListener('pointerleave', ev => ev.buttons || hide());
  handle.addEventListener('mousedown', ev => {
    ev.preventDefault();
    hide();
    hideTip();
    eh.start(on);
  });
  net.addEventListener('mouseleave', ev => ev.relatedTarget === handle || hide());
  addEventListener('scroll', hide, true);
  // the drag began on the handle, outside the library's box, so the library does not see it end: letting go is taken here
  addEventListener('mouseup', ev => { up = ev; eh?.stop(); });
  addEventListener('pointerdown', ev => menu.contains(ev.target) || shut(), true);
  addEventListener('keydown', ev => {
    if (ev.key === 'Escape' && open) {
      ev.stopPropagation();
      shut();
    } else if ((ev.metaKey || ev.ctrlKey) && ev.key === 'z' && !ev.target.closest('input, textarea, select')) {
      ev.preventDefault();
      undo();
    }
  }, true);

  window.onNetwork = cy => {
    if (cy === graph) return;
    graph = cy;
    eh = cy.edgehandles({snapThreshold: 10, edgeParams: () => ({classes: 'eh-new'})});
    const line = {'line-fill': 'solid', 'line-color': C.ink, 'line-style': 'dashed', 'line-opacity': .7, 'target-arrow-shape': 'triangle',
      'line-gradient-stop-colors': `${C.ink} ${C.ink}`};
    cy.style()
      .selector('.eh-ghost-edge, edge.eh-preview, edge.eh-new').style(line)
      .selector('edge.eh-saved').style({...line, 'line-opacity': 1})
      .selector('.eh-ghost-edge.eh-preview-active').style({opacity: 0})
      // the library's own invisible dot at the pointer has none of the data the dots are drawn from
      .selector('node.eh-ghost-node').style({width: 1, height: 1, 'background-color': C.bg, 'z-index': 0})
      .selector('node.eh-source, node.eh-target').style({'border-color': C.ink, 'border-width': px(2.4)})
      .update();
    cy.on('mouseover', 'node', ev => {
      if (!$('v-network').checked || eh.active) return;   // in the Relations view only
      clearTimeout(wait);
      place(ev.target);
    });
    cy.on('mouseout', 'node', () => { wait = setTimeout(hide, 300); });
    cy.on('grab viewport', hide);
    cy.on('ehcomplete', async (ev, source, target, edge) => {
      const at = up;
      hideTip();
      const ask = new URLSearchParams({subject: source.id(), target: target.id()});
      const r = await fetch(`labels?${ask}`), labels = r.ok ? await r.json() : [];
      if (!labels.length) return edge.remove();
      menu.replaceChildren(...labels.map(label => {
        const b = Object.assign(document.createElement('button'), {type: 'button', className: 'chip', textContent: SAY[label] || words(label)});
        b.setAttribute('role', 'menuitem');
        b.addEventListener('click', () => save(label, edge));
        return b;
      }));
      Object.assign(menu.style, {left: `${at.clientX + 10}px`, top: `${at.clientY + 10}px`});
      menu.hidden = false;
      open = edge;
      menu.firstChild.focus();
    });
  };
})();
