#!/usr/bin/env python3
"""
Program to merge all JSONL files in ExamDataset into a single large JSONL dataset.
Combines all exam questions into one comprehensive JSONL file.
"""

import json
import glob
import os
from collections import defaultdict

def merge_jsonl_files(base_dir, output_file="merged_exam_dataset.jsonl"):
    """
    Merge all JSONL files in the given directory into a single JSONL file.

    Args:
        base_dir (str): Base directory to search for JSONL files
        output_file (str): Output file path for the merged dataset

    Returns:
        dict: Summary statistics of the merge operation
    """
    # Find all .jsonl files recursively
    jsonl_pattern = os.path.join(base_dir, "**", "*.jsonl")
    jsonl_files = glob.glob(jsonl_pattern, recursive=True)

    print(f"Found {len(jsonl_files)} JSONL files to merge")

    # Initialize statistics
    stats = {
        'total_files': len(jsonl_files),
        'total_questions': 0,
        'files_processed': 0,
        'files_with_errors': 0,
        'file_details': []
    }

    # Open output file for writing
    with open(output_file, 'w', encoding='utf-8') as outfile:
        # Process each JSONL file
        for file_path in sorted(jsonl_files):
            file_questions = 0
            file_errors = 0

            try:
                with open(file_path, 'r', encoding='utf-8') as infile:
                    for line_num, line in enumerate(infile, 1):
                        line = line.strip()
                        if not line:
                            continue

                        try:
                            # Try to parse as a complete JSON object
                            try:
                                json_obj = json.loads(line)
                                # Write to output file
                                json.dump(json_obj, outfile, ensure_ascii=False)
                                outfile.write('\n')
                                file_questions += 1
                                stats['total_questions'] += 1

                            except json.JSONDecodeError:
                                # Handle malformed JSONL where multiple objects are on one line
                                if '},' in line:
                                    # Split by '},' and process each object
                                    objects = line.split('},')
                                    for i, obj_str in enumerate(objects):
                                        if i < len(objects) - 1:  # Not the last object
                                            obj_str += '}'
                                        obj_str = obj_str.strip()
                                        if obj_str:
                                            try:
                                                json_obj = json.loads(obj_str)
                                                # Write to output file
                                                json.dump(json_obj, outfile, ensure_ascii=False)
                                                outfile.write('\n')
                                                file_questions += 1
                                                stats['total_questions'] += 1
                                            except json.JSONDecodeError:
                                                file_errors += 1
                                                continue
                                else:
                                    file_errors += 1
                                    continue

                        except Exception as e:
                            file_errors += 1
                            continue

            except Exception as e:
                print(f"Error reading {file_path}: {e}")
                stats['files_with_errors'] += 1
                file_errors += 1

            # Record file details
            file_info = {
                'file_path': file_path.replace(base_dir + '/', ''),
                'questions': file_questions,
                'errors': file_errors
            }
            stats['file_details'].append(file_info)
            stats['files_processed'] += 1

            print(f"Processed: {file_path} - {file_questions} questions, {file_errors} errors")

    return stats

def validate_merged_file(file_path):
    """
    Validate the merged JSONL file by counting lines and checking format.

    Args:
        file_path (str): Path to the merged JSONL file

    Returns:
        dict: Validation results
    """
    validation = {
        'total_lines': 0,
        'valid_json_objects': 0,
        'invalid_lines': 0,
        'sample_questions': []
    }

    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            for line_num, line in enumerate(file, 1):
                line = line.strip()
                if line:
                    validation['total_lines'] += 1
                    try:
                        json_obj = json.loads(line)
                        validation['valid_json_objects'] += 1

                        # Collect sample questions (first 5)
                        if len(validation['sample_questions']) < 5:
                            validation['sample_questions'].append({
                                'line': line_num,
                                'question_id': json_obj.get('questionId', 'Unknown'),
                                'question_preview': json_obj.get('question', '')[:100] + '...' if len(json_obj.get('question', '')) > 100 else json_obj.get('question', '')
                            })

                    except json.JSONDecodeError:
                        validation['invalid_lines'] += 1

    except Exception as e:
        validation['error'] = str(e)

    return validation

def generate_merge_report(stats, validation, output_file="merge_report.txt"):
    """
    Generate a human-readable report of the merge operation.

    Args:
        stats (dict): Merge statistics
        validation (dict): Validation results
        output_file (str): Output file path for the report
    """
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("JSONL DATASET MERGE REPORT\n")
        f.write("=" * 80 + "\n\n")

        f.write("📊 MERGE STATISTICS:\n")
        f.write(f"Total input files: {stats['total_files']}\n")
        f.write(f"Files processed: {stats['files_processed']}\n")
        f.write(f"Files with errors: {stats['files_with_errors']}\n")
        f.write(f"Total questions merged: {stats['total_questions']}\n")
        f.write(".1f")
        f.write("\n\n")

        f.write("📋 VALIDATION RESULTS:\n")
        f.write(f"Total lines in merged file: {validation['total_lines']}\n")
        f.write(f"Valid JSON objects: {validation['valid_json_objects']}\n")
        f.write(f"Invalid lines: {validation['invalid_lines']}\n")
        f.write(".1f")
        f.write("\n\n")

        if validation['sample_questions']:
            f.write("🔍 SAMPLE QUESTIONS:\n")
            for sample in validation['sample_questions']:
                f.write(f"  Line {sample['line']}: {sample['question_id']} - {sample['question_preview']}\n")
            f.write("\n")

        if stats['files_with_errors'] > 0:
            f.write("⚠️  FILES WITH PROCESSING ERRORS:\n")
            for file_info in stats['file_details']:
                if file_info['errors'] > 0:
                    f.write(f"  {file_info['file_path']}: {file_info['questions']} questions, {file_info['errors']} errors\n")
            f.write("\n")

        f.write("📁 FILE DETAILS:\n")
        for file_info in stats['file_details']:
            status = "✅" if file_info['errors'] == 0 else "⚠️ "
            f.write(f"  {status} {file_info['file_path']}: {file_info['questions']} questions\n")

        f.write("\n" + "=" * 80 + "\n")
        f.write("MERGE OPERATION COMPLETED SUCCESSFULLY!\n")
        f.write("=" * 80 + "\n")

    print(f"Merge report saved to {output_file}")

if __name__ == "__main__":
    base_directory = "ExamDataset"
    output_file = "merged_exam_dataset.jsonl"
    report_file = "merge_report.txt"

    print("Starting JSONL dataset merge operation...")
    print(f"Merging all JSONL files from {base_directory} into {output_file}")

    # Perform the merge
    stats = merge_jsonl_files(base_directory, output_file)

    # Validate the merged file
    print(f"\nValidating merged file: {output_file}")
    validation = validate_merged_file(output_file)

    # Generate report
    generate_merge_report(stats, validation, report_file)

    # Print summary to console
    print("\n" + "=" * 60)
    print("MERGE OPERATION SUMMARY")
    print("=" * 60)
    print(f"✅ Successfully merged {stats['total_questions']} questions from {stats['files_processed']} files")
    print(f"📄 Output file: {output_file}")
    print(f"📊 Report file: {report_file}")
    print(f"🔍 Validation: {validation['valid_json_objects']}/{validation['total_lines']} lines valid ({validation['valid_json_objects']/validation['total_lines']*100:.1f}%)")

    if stats['files_with_errors'] > 0:
        print(f"⚠️  {stats['files_with_errors']} files had processing errors")
    else:
        print("✅ All files processed without errors")

    print("=" * 60)

