import json
import pathlib
import zipfile

directory = pathlib.Path(__file__).resolve().parent
repository = (directory / 'liferay-portal').resolve()
extensions = {'.java', '.js', '.jsx', '.ts', '.tsx', '.jsp'}
count = 0
with zipfile.ZipFile(directory / 'liferay-source.zip') as archive:
    for entry in archive.infolist():
        if entry.is_dir():
            continue
        relative = pathlib.PurePosixPath(entry.filename).parts[1:]
        if not relative or pathlib.PurePosixPath(*relative).suffix.lower() not in extensions:
            continue
        destination = repository.joinpath(*relative).resolve()
        if not destination.is_relative_to(repository):
            raise ValueError('Archive path escapes benchmark checkout')
        # The absolute target is validated before adding Windows long-path syntax.
        long_destination = pathlib.Path('\\\\?\\' + str(destination))
        long_destination.parent.mkdir(parents=True, exist_ok=True)
        long_destination.write_bytes(archive.read(entry))
        count += 1
        if count % 10000 == 0:
            print(f'Extracted {count} source files', flush=True)
print(json.dumps({'sourceFilesExtracted': count}), flush=True)
