# Contributing

Bug reports, ideas and pull requests are welcome.

- **Something broke?** [Open an issue](https://github.com/ParallelView/stereopair/issues) with your computer and graphics card, what you did, and the log. In the app, **Show log** opens its folder.
- **Changing code?** [Run from source](docs/run-from-source.md), and run the tests before you send a pull request:

  ```bash
  uv pip install -p .venv -e ".[dev]"
  .venv/bin/python -m pytest
  ```

By sending a pull request, you confirm that you have the right to share your work under this repository's [license](LICENSE). Please follow the [code of conduct](CODE_OF_CONDUCT.md).
