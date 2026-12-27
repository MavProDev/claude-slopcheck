"use strict";

/** server.maxBody with prefix APP_ becomes APP_SERVER__MAX_BODY. */
function variableName(settingPath, prefix) {
  const name = settingPath
    .replace(/([a-z0-9])([A-Z])/g, "$1_$2")
    .replace(/-/g, "_")
    .replace(/\./g, "__");
  return prefix + name.toUpperCase();
}

function envLayer(schema, env, cwd) {
  const settings = [];
  for (const field of schema.fields.values()) {
    const value = env[field.env];
    if (value !== undefined) {
      settings.push({ path: field.path, value, append: false, from: field.env });
    }
  }
  return { name: "environment", dir: cwd, settings };
}

module.exports = { envLayer, variableName };
