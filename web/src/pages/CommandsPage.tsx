import { CodeBlock, H1, H2, InlineCode, P, Table } from "../components/Doc";
import cli from "../data/cli.json";

const BLURBS: Record<string, string> = {
  status: "USB identity + model status probes (TSPL ~!T/I/A/F/C allow-list).",
  media: "Read/apply media geometry from ALLCONFIG + local cache.",
  cutter: "Post-print cutter / tear / peel mode (TSPL2 SET CUTTER/TEAR/PEEL).",
  offset: "TSPL OFFSET fine-tune for peel/cutter stop.",
  feed: "FEED / BACKFEED by mm or dots.",
  config: "SPEED, DENSITY, DIRECTION, REFERENCE, codepage, …",
  device: "SELFTEST and device-level helpers.",
  print: "Print images/documents as TSPL BITMAP jobs.",
  raw: "Send a raw TSPL file or -c command string.",
  query: "Low-level TSPL query helpers.",
};

export default function CommandsPage() {
  return (
    <article>
      <H1>Commands reference</H1>
      <P>
        Invocation:{" "}
        <InlineCode>xprinter [global options] &lt;command&gt; [options]</InlineCode>
      </P>
      <CodeBlock>{`xprinter status
xprinter --model t461 media
xprinter print --help`}</CodeBlock>

      <H2>Global options</H2>
      <Table
        headers={["Option", "Meaning"]}
        rows={[
          [<InlineCode key="m">--model / -m</InlineCode>, "Force model plugin (default: USB auto-detect)"],
          [<InlineCode key="d">--device</InlineCode>, "usblp device path override"],
          [<InlineCode key="j">--json</InlineCode>, "Machine-readable status where supported"],
        ]}
      />

      <H2>Commands</H2>
      <Table
        headers={["Command", "Description"]}
        rows={cli.commands.map((c) => [
          <InlineCode key={c.name}>{c.name}</InlineCode>,
          c.help || BLURBS[c.name] || "—",
        ])}
      />

      <H2>Print highlights</H2>
      <Table
        headers={["Flag", "Role"]}
        rows={[
          [<InlineCode key="1">--scale</InlineCode>, "none | fit | fit-width | fit-height"],
          [<InlineCode key="2">--fit</InlineCode>, "fill | cover | contain | none"],
          [<InlineCode key="3">--fit-count C</InlineCode>, "Max labels / tile grid budget"],
          [<InlineCode key="4">--scale-up</InlineCode>, "Allow contain / fit-width / fit-height to enlarge"],
          [<InlineCode key="5">--image-type</InlineCode>, "portrait | animal | food | landscape | product | scan | anime"],
          [
            <InlineCode key="6">--dither</InlineCode>,
            "none | threshold | floyd | ordered | bluenoise | atkinson | jarvis | stucki | ostromoukhov | zhoufang | structure",
          ],
          [<InlineCode key="7">--threshold</InlineCode>, "Locks binarization waterline (skips histogram shift)"],
        ]}
      />
    </article>
  );
}
