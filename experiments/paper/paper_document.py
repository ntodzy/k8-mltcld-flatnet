"""Write editable Word paragraphs/tables and embedded PNGs using standard OOXML."""
from pathlib import Path
import re
import struct
import zipfile
from xml.sax.saxutils import escape

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'


def plain(text):
    text=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',text)
    return text.replace('**','').replace('`','')


def paragraph(text,style=None):
    props=f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ''
    return '<w:p>'+props+'<w:r><w:t xml:space="preserve">'+escape(plain(text))+'</w:t></w:r></w:p>'


def table(lines):
    rows=[[cell.strip().replace('\\|','|') for cell in line.strip().strip('|').split('|')] for line in lines]
    rows=[r for r in rows if not all(re.fullmatch(r':?-+:?',c) for c in r)]
    width=9360//len(rows[0])
    xml=['<w:tbl><w:tblPr><w:tblStyle w:val="PaperTable"/><w:tblW w:w="9360" w:type="dxa"/>'
         '<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>'+''.join(f'<w:gridCol w:w="{width}"/>' for _ in rows[0])+'</w:tblGrid>']
    for index,row in enumerate(rows):
        xml.append('<w:tr><w:trPr><w:cantSplit/>'+('<w:tblHeader/>' if index==0 else '')+'</w:trPr>')
        for cell in row:
            shading='<w:shd w:fill="E8EEF3"/>' if index==0 else ''
            xml.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>'+shading+'</w:tcPr>'+
                       '<w:p><w:pPr><w:spacing w:after="55"/></w:pPr><w:r><w:rPr><w:sz w:val="17"/>'+
                       ('<w:b/>' if index==0 else '')+'</w:rPr><w:t xml:space="preserve">'+
                       escape(plain(cell))+'</w:t></w:r></w:p></w:tc>')
        xml.append('</w:tr>')
    xml.append('</w:tbl>')
    return ''.join(xml)


def image_paragraph(path,rel,index):
    data=path.read_bytes()
    if data[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('Expected a PNG image')
    width,height=struct.unpack('!II',data[16:24]);cx=5943600;cy=int(cx*height/width)
    if cy>6858000:cx=int(cx*6858000/cy);cy=6858000
    xml=f'''<w:p><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">
<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{index}" name="Figure {index}"/>
<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
<pic:pic><pic:nvPicPr><pic:cNvPr id="{index}" name="{escape(path.name)}"/><pic:cNvPicPr/></pic:nvPicPr>
<pic:blipFill><a:blip r:embed="{rel}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>
</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'''
    return xml,data


def write_docx(markdown_path,output):
    text=markdown_path.read_text()
    text=re.sub(r'<!--.*?-->','',text,flags=re.S)
    lines=text.splitlines();body=[];media=[];i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('|'):
            group=[]
            while i<len(lines) and lines[i].strip().startswith('|'):group.append(lines[i]);i+=1
            body.append(table(group));body.append(paragraph(''));continue
        match=re.fullmatch(r'!\[([^\]]*)\]\(([^)]+)\)',line)
        if match:
            path=(markdown_path.parent/match.group(2)).resolve();index=len(media)+1
            xml,data=image_paragraph(path,'rIdImage'+str(index),index)
            body.extend([xml,paragraph(match.group(1),'Caption')]);media.append(data);i+=1;continue
        match=re.match(r'^(#{1,6})\s+(.*)',line)
        if match:
            level=len(match.group(1));style='Title' if level==1 else 'Heading'+str(min(level-1,3))
            body.append(paragraph(match.group(2),style));i+=1;continue
        group=[line];i+=1
        while i<len(lines) and lines[i].strip() and not lines[i].lstrip().startswith(('|','#','![')):
            group.append(lines[i].strip());i+=1
        body.append(paragraph(' '.join(group)))
    section='<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1080" w:right="1440" w:bottom="1080" w:left="1440"/></w:sectPr>'
    document=f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="{W}" xmlns:r="{R}" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><w:body>{''.join(body)}{section}</w:body></w:document>'''
    styles=f'''<?xml version="1.0" encoding="UTF-8"?><w:styles xmlns:w="{W}">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Cambria" w:hAnsi="Cambria"/><w:sz w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:after="240"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="Caption"/><w:rPr><w:i/><w:sz w:val="19"/></w:rPr></w:style>
<w:style w:type="table" w:styleId="PaperTable"><w:name w:val="Paper Table"/><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4"/><w:left w:val="single" w:sz="4"/><w:bottom w:val="single" w:sz="4"/><w:right w:val="single" w:sz="4"/><w:insideH w:val="single" w:sz="4"/><w:insideV w:val="single" w:sz="4"/></w:tblBorders><w:tblCellMar><w:top w:w="65" w:type="dxa"/><w:left w:w="65" w:type="dxa"/><w:bottom w:w="65" w:type="dxa"/><w:right w:w="65" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>'''
    for n,size in [(1,29),(2,25),(3,23)]:
        styles+=f'<w:style w:type="paragraph" w:styleId="Heading{n}"><w:name w:val="heading {n}"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:outlineLvl w:val="{n-1}"/><w:spacing w:before="220" w:after="100"/></w:pPr><w:rPr><w:b/><w:sz w:val="{size}"/></w:rPr></w:style>'
    styles+='</w:styles>'
    rels=f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdStyles" Type="{R}/styles" Target="styles.xml"/>'
    for index in range(1,len(media)+1):rels+=f'<Relationship Id="rIdImage{index}" Type="{R}/image" Target="media/image{index}.png"/>'
    rels+='</Relationships>'
    content='''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>'''
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('[Content_Types].xml',content)
        archive.writestr('_rels/.rels',f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr('word/document.xml',document);archive.writestr('word/styles.xml',styles)
        archive.writestr('word/_rels/document.xml.rels',rels)
        for index,data in enumerate(media,1):archive.writestr(f'word/media/image{index}.png',data)
