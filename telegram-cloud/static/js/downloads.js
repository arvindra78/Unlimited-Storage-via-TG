(() => {
    const supportsStreamingToDisk =
        typeof window.showSaveFilePicker === 'function' &&
        typeof window.ReadableStream !== 'undefined';

    if (!supportsStreamingToDisk) return;

    document.querySelectorAll('[data-progressive-download]').forEach((link) => {
        link.addEventListener('click', async (event) => {
            event.preventDefault();

            let fileHandle;
            try {
                fileHandle = await window.showSaveFilePicker({
                    suggestedName: link.dataset.filename || 'download'
                });
            } catch (error) {
                if (error.name !== 'AbortError') showDownloadError(link, error);
                return;
            }

            const panel = getProgressPanel(link);
            const progress = panel.querySelector('progress');
            const label = panel.querySelector('[data-progress-label]');
            link.setAttribute('aria-busy', 'true');
            panel.hidden = false;
            label.textContent = 'Starting download…';
            progress.value = 0;

            let writer;
            try {
                writer = await fileHandle.createWritable();
                const response = await fetch(link.href, { credentials: 'same-origin' });
                if (!response.ok || !response.body || response.redirected || (response.headers.get('Content-Type') || '').includes('text/html')) {
                    throw new Error(`Download failed (${response.status})`);
                }

                const total = Number(response.headers.get('Content-Length')) || 0;
                const reader = response.body.getReader();
                let received = 0;

                while (true) {
                    const { done, value } = await reader.read();
                    if (done) break;
                    await writer.write(value);
                    received += value.byteLength;

                    if (total > 0) {
                        const percent = Math.min(100, Math.round((received / total) * 100));
                        progress.value = percent;
                        label.textContent = `Downloading ${percent}% · ${formatBytes(received)} of ${formatBytes(total)}`;
                    } else {
                        label.textContent = `Downloading · ${formatBytes(received)}`;
                    }
                }

                await writer.close();
                progress.value = 100;
                label.textContent = `Download complete · ${formatBytes(received)}`;
            } catch (error) {
                try { await writer?.abort(); } catch (_) { /* The destination may already be closed. */ }
                label.textContent = error.message || 'Download failed. Please try again.';
                panel.dataset.state = 'error';
            } finally {
                link.removeAttribute('aria-busy');
            }
        });
    });

    function getProgressPanel(link) {
        const card = link.closest('.file-item, .group');
        let panel = card.querySelector('.download-progress-panel');
        if (!panel) {
            panel = document.createElement('div');
            panel.className = 'download-progress-panel';
            panel.hidden = true;

            const progress = document.createElement('progress');
            progress.max = 100;
            progress.value = 0;
            const label = document.createElement('span');
            label.dataset.progressLabel = '';
            panel.append(progress, label);
            card.append(panel);
        }
        delete panel.dataset.state;
        return panel;
    }

    function showDownloadError(link, error) {
        const panel = getProgressPanel(link);
        panel.hidden = false;
        panel.dataset.state = 'error';
        panel.querySelector('[data-progress-label]').textContent = error.message || 'Could not start the download.';
    }

    function formatBytes(bytes) {
        if (!bytes) return '0 B';
        const units = ['B', 'KB', 'MB', 'GB'];
        const unit = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
        return `${(bytes / Math.pow(1024, unit)).toFixed(unit === 0 ? 0 : 1)} ${units[unit]}`;
    }
})();
