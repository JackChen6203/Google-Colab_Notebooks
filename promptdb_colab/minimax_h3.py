"""Seed the article's pinned I2V workflow with Colab-compatible defaults."""

import hashlib
import json
from pathlib import Path
import urllib.request
from tempfile import NamedTemporaryFile

NAME = 'MiniMax_H3_ErosMax_I2V_2Pass.json'
SOURCE = (
    'https://huggingface.co/LokkenJP/TenEros_Max_optimized_learned/resolve/'
    '51e87745d4f14a7122ea3eb05ac080ce9f7b8f21/'
    'SampleWorkFlowTwoPassOptimized/H3_Turbo_2Pass_ErosMax_v1_simple_v4b.json'
)
SHA256 = 'd5eedbf943397d214f8ba92d33d0c7b9ca75cc18e34096804dbab3bdee512736'


def seed(workflows):
    """Download the source once and preserve the user's saved copy."""
    destination = Path(workflows) / NAME
    if destination.exists():
        return destination

    with urllib.request.urlopen(SOURCE, timeout=30) as response:
        contents = response.read()
    if hashlib.sha256(contents).hexdigest() != SHA256:
        raise ValueError('MiniMax H3 workflow SHA256 mismatch')

    workflow = json.loads(contents)
    nodes = {node['id']: node for node in workflow['nodes']}
    # The source opens in T2V mode. Enable image conditioning in both passes.
    for node_id in (9, 181, 182, 184, 190):
        nodes[node_id]['mode'] = 0
    nodes[17]['widgets_values'][0] = 3
    nodes[94]['widgets_values'][0] = True
    nodes[30]['widgets_values'][0] = (
        '10Eros_Max_8stepTurbo_v1.0_hybrid_activation_learned_compact_w4w6int8_14.50gb.safetensors'
    )
    nodes[30]['properties']['models'] = []

    # Route decoded frames directly to the decode-order dependency and encoder.
    # The upstream NVIDIA VFX node requires an RTX GPU, which excludes Colab T4.
    workflow['nodes'].remove(nodes[39])
    workflow['links'] = [link for link in workflow['links'] if link[0] not in (337, 428)]
    encoder_link = next(link for link in workflow['links'] if link[0] == 429)
    encoder_link[1:3] = [151, 1]
    nodes[151]['outputs'][1]['links'] = [429]
    nodes[151]['inputs'][10].update(link=None, label='Unused external image dependency')

    generation = next(graph for graph in workflow['definitions']['subgraphs']
                      if graph['id'] == nodes[151]['type'])
    generation['inputs'][10].update(linkIds=[], label='Unused external image dependency')
    decode_order = next(link for link in generation['links'] if link['id'] == 160)
    decode_order.update(origin_id=25, origin_slot=0)
    video_decoder = next(node for node in generation['nodes'] if node['id'] == 25)
    video_decoder['outputs'][0]['links'].append(160)

    nodes[154]['widgets_values'][0] = (
        '## MiniMax H3 I2V · two-pass\n'
        'Select an opening image and enter the motion, camera and sound prompt. '
        'Preview saves pass 1. Disable Preview for latent upscaling and refinement. '
        'Both modes encode the first-pass audio with the selected video at 24 FPS.\n\n'
        f'[Original LokkenJP workflow]({SOURCE})'
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, delete=False, mode='w',
                            encoding='utf-8') as stream:
        temporary = Path(stream.name)
        try:
            json.dump(workflow, stream, ensure_ascii=False, indent=2)
            stream.close()
            if not destination.exists():
                temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)
    return destination
