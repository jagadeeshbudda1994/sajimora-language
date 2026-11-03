import hashlib
import json
import pathlib
import re
import zipfile

directory = pathlib.Path(__file__).resolve().parent
archive_path = directory / 'liferay-source.zip'
revision = 'ac02feca514d0c84f7f68e7868af46309ee55804'
groups = {}
frameworks = {'jaxRsFiles': 0, 'springMvcFiles': 0}
file_count = 0
with zipfile.ZipFile(archive_path) as archive:
    for entry in archive.infolist():
        if entry.is_dir():
            continue
        parts = pathlib.PurePosixPath(entry.filename).parts
        if parts[0] != 'liferay-portal-' + revision:
            raise ValueError('Unexpected archive root')
        file = '/'.join(parts[1:])
        extension = pathlib.PurePosixPath(file).suffix.lower()
        group = 'java-backend' if extension == '.java' else 'js-ts-frontend' if extension in {'.js','.jsx','.ts','.tsx'} else 'jsp-server-rendered' if extension == '.jsp' else None
        if not group:
            continue
        data = archive.read(entry)
        text = data.decode('utf-8', errors='replace')
        lines = text.splitlines()
        value = groups.setdefault(group, {key: 0 for key in ['files','bytes','physicalLines','nonblankLines','generatedMarkerFiles','generatedMarkerPhysicalLines','testPathFiles','testPathPhysicalLines','mainWebResourceFiles','mainWebResourcePhysicalLines']})
        value['files'] += 1
        value['bytes'] += len(data)
        value['physicalLines'] += len(lines)
        value['nonblankLines'] += sum(bool(line.strip()) for line in lines)
        if re.search(r'@(?:javax\.annotation\.|jakarta\.annotation\.)?Generated\b|auto[- ]generated|automatically generated|generated (?:by|from)|do not (?:edit|modify)', text[:12000], re.I):
            value['generatedMarkerFiles'] += 1
            value['generatedMarkerPhysicalLines'] += len(lines)
        if re.search(r'(?:^|/)(?:test|tests|testIntegration|testUnit|__tests__)/', file):
            value['testPathFiles'] += 1
            value['testPathPhysicalLines'] += len(lines)
        if re.search(r'/src/main/resources/META-INF/resources/|/src/main/webapp/|^portal-web/', file):
            value['mainWebResourceFiles'] += 1
            value['mainWebResourcePhysicalLines'] += len(lines)
        if group == 'java-backend':
            frameworks['jaxRsFiles'] += bool(re.search(r'import\s+(?:javax|jakarta)\.ws\.rs\.', text))
            frameworks['springMvcFiles'] += bool(re.search(r'@(RestController|GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping)\b', text))
        file_count += 1
        if file_count % 20000 == 0:
            print(f'Measured {file_count} archived source files', flush=True)
with archive_path.open('rb') as stream:
    archive_digest = hashlib.file_digest(stream, 'sha256').hexdigest()
result = {'repository':'https://github.com/liferay/liferay-portal','revision':revision,'measurement':'Physical lines and nonblank physical lines from pinned source archive; includes comments. Not cloc code-only SLOC.','sourceGroups':groups,'frameworkEvidence':frameworks,'measuredFiles':file_count,'archiveSha256':archive_digest}
(directory / 'source-size.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2), flush=True)
