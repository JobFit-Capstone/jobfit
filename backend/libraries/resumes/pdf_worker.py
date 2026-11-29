"""Disposable PDF processes: deadlines terminate native parsing as well as waiting."""

import multiprocessing

from libraries.resumes.parser import PDFParseError

PDF_TIMEOUT_SECONDS = 10


class PDFTimeoutError(PDFParseError):
    pass


def _work(connection, function, args):
    from libraries.resumes.document_import import DocumentTooLargeError

    try:
        connection.send((True, function(*args)))
    except (PDFParseError, DocumentTooLargeError) as exc:
        connection.send((False, exc))
    except Exception:
        connection.send((False, PDFParseError("PDF processing failed.")))
    finally:
        connection.close()


def run_pdf_task(function, *args, timeout=None):
    context = multiprocessing.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=_work, args=(sender, function, args), daemon=True)
    try:
        process.start()
        sender.close()
        if not receiver.poll(PDF_TIMEOUT_SECONDS if timeout is None else timeout):
            raise PDFTimeoutError("PDF processing timed out.")
        try:
            success, result = receiver.recv()
        except EOFError:
            raise PDFParseError("PDF processing failed.") from None
        if not success:
            raise result
        return result
    finally:
        sender.close()
        receiver.close()
        if process.pid is not None:
            if process.is_alive():
                process.terminate()
            process.join()
