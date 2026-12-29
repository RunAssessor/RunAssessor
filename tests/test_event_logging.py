"""Warning and error output must not depend on the verbose option."""
import pytest

from runassessor.metadata_handler import MetadataHandler
from runassessor.mzML_assessor import MzMLAssessor
from runassessor.sdrf_handler import SDRFHandler


@pytest.mark.parametrize('verbose', [None, 0, 1, 2])
@pytest.mark.parametrize('kind', ['metadata', 'mzML', 'sdrf'])
def test_events_are_visible_and_recorded(kind, verbose, capsys):
    metadata = MetadataHandler(verbose=verbose)
    metadata.create_template()
    if kind == 'metadata':
        handler = metadata
    elif kind == 'mzML':
        handler = MzMLAssessor('synthetic.mzML', metadata=metadata.metadata,
                               verbose=verbose)
    else:
        handler = SDRFHandler(verbose=verbose)

    if kind == 'sdrf':
        def log(status, code, message):
            handler.log_problem(status, code, 2, 3, message)
        problems = handler.problems
        suffix = ' at line 2, column 3'
    else:
        log = handler.log_event
        problems = handler.metadata['problems']
        suffix = ''

    capsys.readouterr()
    log('WARNING', 'TestWarning', 'Synthetic warning')
    log('WARNING', 'TestWarning', 'Synthetic warning')
    if kind != 'sdrf':
        assert handler.metadata['state']['status'] == 'OK'
    log('ERROR', 'TestError', 'Synthetic error')

    warning = 'WARNING: [TestWarning]: Synthetic warning' + suffix
    error = 'ERROR: [TestError]: Synthetic error' + suffix
    captured = capsys.readouterr()
    assert captured.out == ''
    assert captured.err.splitlines() == [warning, warning, error]
    assert problems['warnings'] == {
        'count': 2, 'codes': {'TestWarning': 2}, 'list': [warning, warning],
    }
    assert problems['errors'] == {
        'count': 1, 'codes': {'TestError': 1}, 'list': [error],
    }
    if kind != 'sdrf':
        state = handler.metadata['state']
        assert (state['status'], state['code'], state['message']) == (
            'ERROR', 'TestError', 'Synthetic error',
        )


@pytest.mark.parametrize('verbose', [0, 1])
def test_info_still_respects_verbosity(verbose, tmp_path, capsys):
    metadata = MetadataHandler(str(tmp_path / 'study.json'), verbose=verbose)
    metadata.create_template()
    metadata.store()
    captured = capsys.readouterr()
    assert captured.out == ''
    if verbose:
        assert 'INFO: Writing study metadata file' in captured.err
    else:
        assert captured.err == ''
    assert (tmp_path / 'study.json').is_file()
