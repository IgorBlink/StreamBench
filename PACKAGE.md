# StreamBench

A Python package for measuring secret exposure, ordinary text loss and playback timing in livestream privacy filters.

[Repository](https://github.com/IgorBlink/StreamBench) · [Setup](https://github.com/IgorBlink/StreamBench/blob/main/docs/public.md) · [Baselines](https://github.com/IgorBlink/StreamBench/blob/main/docs/baselines.md)

## Quickstart

Use Python 3.11 or newer.

```sh
python -m pip install streambench-privacy
streambench demo
```

For video evaluation and dataset downloads, run `python -m pip install 'streambench-privacy[full]'`.

Start with `streambench demo` for a local timing example and ten generated screens. Use `streambench evaluate --quick --baseline text-regions` to test a visual filter against two labelled clips and ten secret-free screens. Install the full extra to fetch the [development videos](https://huggingface.co/datasets/Igorblinkk/StreamBench) automatically. Run `streambench --help` to see all commands.

This package includes the Clean renderer, scorers, adapters and baseline results. Model weights and reserved clips are excluded.
