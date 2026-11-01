"""Mensagens esparsas para console e arquivo, sem configuração na biblioteca."""

import logging


def report(label, index, total):
    if index == 1 or index == total or index % max(1, total // 20) == 0:
        logging.getLogger("floresta_plantada").info("%s: %s/%s janelas", label, index, total)
