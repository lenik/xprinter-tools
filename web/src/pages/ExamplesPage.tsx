import { CodeBlock, H1, H2, P } from "../components/Doc";

export default function ExamplesPage() {
  return (
    <article>
      <H1>Example usage</H1>
      <P>Common workflows against an XP-T461E on usblp.</P>

      <H2>Status & media</H2>
      <CodeBlock>{`xprinter status
xprinter media
xprinter media detect
xprinter media --width 97 --height 63 --gap 2`}</CodeBlock>

      <H2>Print a portrait photo</H2>
      <CodeBlock>{`xprinter print --scale-up --image-type portrait demo/me.jpg
xprinter print --check --scale-up --image-type portrait demo/me.jpg`}</CodeBlock>

      <H2>Print anime / illustration</H2>
      <CodeBlock>{`xprinter print --scale-up --image-type anime demo/lenik.png
# Override preset dither:
xprinter print --scale-up --image-type anime --dither ordered demo/lenik.png`}</CodeBlock>

      <H2>Markdown todo on one label</H2>
      <CodeBlock>{`xprinter print --scale-up --scale fit demo/todo.md`}</CodeBlock>

      <H2>Multi-label poster (fit-width)</H2>
      <CodeBlock>{`xprinter print --scale fit-width --fit-count 2 --scale-up poster.png
# Without --scale-up, content never enlarges (factor ≤ 1).`}</CodeBlock>

      <H2>Test pattern</H2>
      <CodeBlock>{`xprinter print --test
xprinter print --test --ruler --width 104`}</CodeBlock>
    </article>
  );
}
