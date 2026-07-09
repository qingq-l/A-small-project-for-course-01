import { ref } from 'vue'
import html2canvas from 'html2canvas'
import { jsPDF } from 'jspdf'

export function useReportExport() {
  const exporting = ref(false)

  const captureCanvas = async (element, scale = 2) => {
    return html2canvas(element, {
      scale,
      useCORS: true,
      backgroundColor: '#ffffff',
      logging: false
    })
  }

  const addCanvasSlice = (pdf, canvas, sourceY, sourceHeight, x, y, width) => {
    const pageCanvas = document.createElement('canvas')
    pageCanvas.width = canvas.width
    pageCanvas.height = sourceHeight
    const ctx = pageCanvas.getContext('2d')
    ctx.drawImage(canvas, 0, sourceY, canvas.width, sourceHeight, 0, 0, canvas.width, sourceHeight)
    const pageImg = pageCanvas.toDataURL('image/jpeg', 0.95)
    const pageImgHeight = (sourceHeight * width) / canvas.width
    pdf.addImage(pageImg, 'JPEG', x, y, width, pageImgHeight)
    return pageImgHeight
  }

  const addTallCanvasByPages = (pdf, canvas, pageState, config) => {
    const { margin, pageHeight, contentWidth, gap } = config
    const pxToMm = contentWidth / canvas.width
    let sourceY = 0

    while (sourceY < canvas.height) {
      const availableHeight = pageHeight - margin - pageState.y
      const sourceHeight = Math.min(canvas.height - sourceY, Math.max(1, Math.floor(availableHeight / pxToMm)))
      const renderedHeight = addCanvasSlice(pdf, canvas, sourceY, sourceHeight, margin, pageState.y, contentWidth)
      sourceY += sourceHeight
      pageState.y += renderedHeight

      if (sourceY < canvas.height) {
        pdf.addPage()
        pageState.y = margin
      }
    }

    pageState.y += gap
  }

  const exportBlockPDF = async (element, filename) => {
    if (document.fonts?.ready) await document.fonts.ready

    const pdf = new jsPDF('p', 'mm', 'a4')
    const config = {
      pageHeight: 297,
      margin: 12,
      contentWidth: 186,
      gap: 5
    }
    const pageState = { y: config.margin }
    const blocks = Array.from(element.children).filter(child => child instanceof HTMLElement && child.offsetHeight > 0)

    for (const block of blocks) {
      const canvas = await captureCanvas(block)
      const imgData = canvas.toDataURL('image/jpeg', 0.95)
      const imgHeight = (canvas.height * config.contentWidth) / canvas.width
      const pageBottom = config.pageHeight - config.margin

      if (imgHeight <= pageBottom - config.margin) {
        if (pageState.y > config.margin && pageState.y + imgHeight > pageBottom) {
          pdf.addPage()
          pageState.y = config.margin
        }
        pdf.addImage(imgData, 'JPEG', config.margin, pageState.y, config.contentWidth, imgHeight)
        pageState.y += imgHeight + config.gap
      } else {
        if (pageState.y > config.margin) {
          pdf.addPage()
          pageState.y = config.margin
        }
        addTallCanvasByPages(pdf, canvas, pageState, config)
      }
    }

    pdf.save(`${filename}.pdf`)
  }

  const exportSingleCanvasPDF = async (element, filename) => {
    const canvas = await captureCanvas(element)
    const imgData = canvas.toDataURL('image/jpeg', 0.95)
    const pdf = new jsPDF('p', 'mm', 'a4')
    const pdfWidth = 210
    const pdfHeight = 297
    const imgWidth = pdfWidth
    const imgHeight = (canvas.height * pdfWidth) / canvas.width

    if (imgHeight <= pdfHeight) {
      pdf.addImage(imgData, 'JPEG', 0, 0, imgWidth, imgHeight)
    } else {
      const pageHeightPx = (pdfHeight / imgHeight) * canvas.height
      let yOffset = 0
      let pageIndex = 0
      while (yOffset < canvas.height) {
        if (pageIndex > 0) pdf.addPage()
        const srcH = Math.min(pageHeightPx, canvas.height - yOffset)
        addCanvasSlice(pdf, canvas, yOffset, srcH, 0, 0, imgWidth)
        yOffset += pageHeightPx
        pageIndex++
      }
    }

    pdf.save(`${filename}.pdf`)
  }

  const exportToPDF = async (element, filename = '报告') => {
    exporting.value = true
    try {
      if (element.classList?.contains('report-content') && element.children.length > 1) {
        await exportBlockPDF(element, filename)
      } else {
        await exportSingleCanvasPDF(element, filename)
      }
      return true
    } catch (e) {
      console.error('PDF 导出失败', e)
      return false
    } finally {
      exporting.value = false
    }
  }

  const exportToImage = async (element, filename = '报告') => {
    exporting.value = true
    try {
      const canvas = await captureCanvas(element)
      const link = document.createElement('a')
      link.download = `${filename}.png`
      link.href = canvas.toDataURL('image/png')
      link.click()
      return true
    } catch (e) {
      console.error('长图导出失败', e)
      return false
    } finally {
      exporting.value = false
    }
  }

  return { exporting, exportToPDF, exportToImage }
}
