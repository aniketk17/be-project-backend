import re
import PyPDF2
import json

def extract_headings_from_pdf(pdf_path):
    headings = []
    
    # Open the PDF file
    with open(pdf_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)
        
        # Loop through all the pages
        for page_num in range(len(reader.pages)):
            page = reader.pages[page_num]
            text = page.extract_text()
            
            # Regular expression to find headings followed by "Profile Applicability"
            # Capture multi-line headings as well
            pattern = r'([^\n]+(?:\n[^\n]+)*)\nProfile Applicability'
            matches = re.findall(pattern, text)
            
            # Clean up matches by stripping excess whitespace and joining multiline matches
            for match in matches:
                heading = " ".join([line.strip() for line in match.split("\n")])
                headings.append(heading)
    
    return headings

def save_headings_to_json(headings, output_path):
    # Create a dictionary to store the headings
    output_data = {"headings": headings}
    
    # Write the dictionary to a JSON file
    with open(output_path, 'w') as json_file:
        json.dump(output_data, json_file, indent=4)

# Usage example:
pdf_path = '/home/tejas/BMC Hackathon/CIS_CentOS_Linux_6_Benchmark_v3.0.0_ARCHIVE.pdf'
output_json_path = 'extracted_headings_linux.json'

# Extract headings from the PDF
headings = extract_headings_from_pdf(pdf_path)

# Save the extracted headings to a JSON file
save_headings_to_json(headings, output_json_path)

print(f"Headings saved to {output_json_path}")