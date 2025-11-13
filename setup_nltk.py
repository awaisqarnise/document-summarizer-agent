"""
Setup script to download required NLTK data for the document summarizer.

This script downloads the necessary NLTK resources required by the unstructured
package for Markdown document processing.

Run this once after installing requirements:
    python setup_nltk.py
"""

import sys

try:
    import nltk

    print("Downloading required NLTK data...")
    print("=" * 60)

    # List of required NLTK resources
    resources = [
        ('punkt', 'Punkt tokenizer'),
        ('punkt_tab', 'Punkt tokenizer tables'),
        ('averaged_perceptron_tagger', 'POS tagger'),
        ('averaged_perceptron_tagger_eng', 'English POS tagger'),
    ]

    success_count = 0
    failed = []

    for resource_name, description in resources:
        try:
            print(f"\nDownloading {resource_name} ({description})...")
            nltk.download(resource_name, quiet=False)
            success_count += 1
            print(f"✓ {resource_name} downloaded successfully")
        except Exception as e:
            print(f"✗ Failed to download {resource_name}: {e}")
            failed.append((resource_name, str(e)))

    print("\n" + "=" * 60)
    print(f"Summary: {success_count}/{len(resources)} resources downloaded successfully")

    if failed:
        print("\nFailed downloads:")
        for resource_name, error in failed:
            print(f"  - {resource_name}: {error}")
        sys.exit(1)
    else:
        print("\n✓ All NLTK resources downloaded successfully!")
        print("\nYou can now use the Markdown loader without issues.")
        sys.exit(0)

except ImportError:
    print("Error: NLTK is not installed.")
    print("Please install it first: pip install nltk==3.8.1")
    sys.exit(1)
