import { CodeBlock, H1, H2, InlineCode, P, Table } from "../components/Doc";

export default function ModelsPage() {
  return (
    <article>
      <H1>Models support</H1>
      <P>
        Models are plugins under <InlineCode>src/xplib/models/</InlineCode>.
        Omit <InlineCode>--model</InlineCode> to auto-detect from USB.
      </P>

      <Table
        headers={["Plugin", "Hardware", "Notes"]}
        rows={[
          [
            <InlineCode key="t">t461</InlineCode>,
            "XP-T461E",
            "ALLCONFIG media, TSPL BITMAP, 300dpi job coords",
          ],
        ]}
      />

      <H2>Detect</H2>
      <CodeBlock>{`xprinter status
xprinter --model t461 status`}</CodeBlock>

      <H2>Adding a model</H2>
      <ol className="mb-4 list-decimal space-y-1 pl-5 text-[15px]">
        <li>
          Subclass <InlineCode>ModelPlugin</InlineCode> and decorate with{" "}
          <InlineCode>@register</InlineCode>.
        </li>
        <li>Implement the commands you support; raise UnsupportedCommand otherwise.</li>
        <li>Keep TSPL status probes on an allow-list (avoid DUMP MODE).</li>
      </ol>
    </article>
  );
}
