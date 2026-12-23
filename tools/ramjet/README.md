# ramjet

ramjet builds your PyTorch worktree on [Modal](https://modal.com) and runs commands or tests there, on GPUs your machine doesn't have. It takes your changes as they are, uncommitted and untracked files included, so you don't need to commit, push or build anything yourself.

Edits inside submodules are not sent, and edits to `.ci/docker` don't change the image that ramjet builds on.

## Setup

```
pip install modal
modal token new
```

## Usage

Pick a GPU with `--gpu`, or leave it out to use only CPUs. `--help` lists the other options.

### Test

```
python -m tools.ramjet --gpu L4 test test/dynamo
python -m tools.ramjet --gpu L4 test test/test_nn.py -- -k linear
python -m tools.ramjet --gpu L4 test test/test_nn.py::TestNN::test_linear_broadcasting
```

`test` runs a directory, a file or a single test through `run_test.py`, as CI does, spread over many containers. `test --help` says more.

On a GPU, it leaves out the same tests as CUDA CI: the CPU variants of device tests and, when you name a directory, `GENERIC` classes. Run it without `--gpu` for those. Tests that CI has disabled do run.

### Arbitrary commands

```
python -m tools.ramjet --gpu H100 run python repro.py
```

`run` runs any command. Its sandbox stays warm for up to 5 minutes afterwards so that your next run starts faster. That time is billed too.

## Time and cost

Modal bills your workspace. `test` shows what a run cost, and builds cost about this much:

| Build | Time | Cost |
| --- | --- | --- |
| First in the workspace | 20-25 min (CPU only: 10 min) | $2-3 (CPU only: $1) |
| First in a worktree, for each type of GPU | 2.5-4.5 min | $0.10 |
| After a C++ change | 1 min | a few cents |
| After a Python change | usually no build | |

Build variables such as `DEBUG=1` work as they do locally.

## Changing ramjet

- Log with `log` from `logger.py`. Use `print` only for output that belongs on stdout.
- Don't raise an error for the user to read: call `log.error`, then `sys.exit`. Code that runs in a container may raise.
- Before and after a change to how tests are scheduled, run `python -m tools.ramjet stress` and compare the times. It costs about $0.90. Don't edit ramjet while it runs.
