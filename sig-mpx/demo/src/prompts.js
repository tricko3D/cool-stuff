const COPIED_MS = 1600;

function element(tag, text, className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

async function copy(button, text) {
  const label = button.textContent;
  button.disabled = true;
  button.textContent = await navigator.clipboard.writeText(text).then(() => "Copied", () => "Copy blocked");
  setTimeout(() => {
    button.textContent = label;
    button.disabled = false;
  }, COPIED_MS);
}

function item({ title, prompt, note }) {
  const row = document.createElement("li");
  const button = element("button", "Copy");
  button.setAttribute("aria-label", `Copy prompt: ${title}`);
  button.addEventListener("click", () => copy(button, prompt));
  const heading = document.createElement("div");
  heading.className = "bar";
  heading.append(element("h3", title), button);
  row.append(heading, element("blockquote", prompt));
  if (note) row.append(element("p", note));
  return row;
}

export async function bindPrompts() {
  const dialog = document.querySelector("#prompts");
  document.querySelector("#open-prompts").addEventListener("click", () => dialog.showModal());
  document.querySelector("#close-prompts").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => event.target === dialog && dialog.close());
  const list = dialog.querySelector("ol");
  try {
    const prompts = await fetch("prompts.json").then((response) => response.json());
    list.replaceChildren(...prompts.map(item));
    const everything = prompts.map(({ title, prompt }) => `${title}\n\n${prompt}`).join("\n\n---\n\n");
    document.querySelector("#copy-prompts").addEventListener("click", (event) => copy(event.currentTarget, everything));
  } catch {
    list.replaceChildren(element("li", "The prompts could not load. Reload the page to try again."));
  }
}
