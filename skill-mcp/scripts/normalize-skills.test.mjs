import assert from "node:assert/strict";
import test from "node:test";
import { normalizeSkillMarkdown } from "./normalize-skills.mjs";

test("escapes angle brackets in the description only", () => {
  const input = "---\nname: hunt-xss\ndescription: Test <script> and </tenant> in scope\n---\n\nUse <script> in the body.\n";
  const output = normalizeSkillMarkdown(input);
  assert.match(output, /^description: Test &lt;script&gt; and &lt;\/tenant&gt; in scope$/m);
  assert.match(output, /Use <script> in the body\./);
});

test("leaves a clean skill untouched", () => {
  const input = "---\nname: clean\ndescription: Plain description. Use when testing.\n---\n\nBody.\n";
  assert.equal(normalizeSkillMarkdown(input), input);
});

test("leaves files without frontmatter untouched", () => {
  const input = "# no frontmatter\n\n<script>\n";
  assert.equal(normalizeSkillMarkdown(input), input);
});
