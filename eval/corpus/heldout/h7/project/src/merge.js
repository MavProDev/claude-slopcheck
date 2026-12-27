"use strict";

const { toList } = require("./formats");

function sourceOf(layer, item) {
  return item.from ? `${layer.name} ${item.from}` : layer.name;
}

function retire(history) {
  for (const step of history) step.live = false;
}

/**
 * Apply the layers in order, weakest first.
 *
 * Every entry remembers the layer that decided it and a history with one step
 * per layer that touched it. Steps that are part of the final value are live.
 */
function merge(schema, layers) {
  const entries = new Map();
  const problems = [];
  const unknown = [];

  function reset(name, source) {
    const entry = entries.get(name);
    if (!entry) return;
    const { history, initial } = entry;
    retire(history);
    history.push({ source, shown: "(reset)", live: false });
    if (initial) {
      history[0].live = true;
      Object.assign(entry, initial);
    } else {
      entries.delete(name);
    }
  }

  function apply(field, item, layer) {
    const source = sourceOf(layer, item);
    const current = entries.get(field.path);
    const history = current ? current.history : [];
    const step = { source, shown: JSON.stringify(item.value), live: true };
    let value = item.value;
    if (item.append) {
      const list = current ? toList(current.value) : [];
      list.push(...toList(item.value));
      value = list;
      step.shown = `+ ${step.shown}`;
    } else {
      retire(history);
    }
    history.push(step);
    const settled = { value, source, dir: layer.dir };
    const initial = current ? current.initial : layer.name === "defaults" ? settled : null;
    entries.set(field.path, { field, secret: Boolean(field.secret), history, initial, ...settled });
  }

  for (const layer of layers) {
    for (const item of layer.settings) {
      const source = sourceOf(layer, item);
      const field = schema.fields.get(item.path);
      if (item.value === null && !item.append && schema.under(item.path).length > 0) {
        for (const name of schema.under(item.path)) reset(name, source);
      } else if (!field) {
        const hint = schema.suggest(item.path);
        const message = `unknown setting${hint ? `, did you mean ${hint}?` : ""}`;
        unknown.push({ path: item.path, message, source });
      } else if (item.append && field.type !== "list") {
        problems.push({ path: item.path, message: "only a list can be added to", source });
      } else {
        apply(field, item, layer);
      }
    }
  }
  return { entries, problems, unknown };
}

module.exports = { merge };
