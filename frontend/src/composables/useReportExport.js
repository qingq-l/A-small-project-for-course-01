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

  const exportToPDF = async (element, filename = '报告') => {
    exporting.value = true
    try {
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
          const srcY = yOffset
          const srcH = Math.min(pageHeightPx, canvas.height - yOffset)
          const pageCanvas = document.createElement('canvas')
          pageCanvas.width = canvas.width
          pageCanvas.height = srcH
          const ctx = pageCanvas.getContext('2d')
          ctx.drawImage(canvas, 0, srcY, canvas.width, srcH, 0, 0, canvas.width, srcH)
          const pageImg = pageCanvas.toDataURL('image/jpeg', 0.95)
          const pageImgH = (srcH * pdfWidth) / canvas.width
          pdf.addImage(pageImg, 'JPEG', 0, 0, imgWidth, pageImgH)
          yOffset += pageHeightPx
          pageIndex++
        }
      }

      pdf.save(`${filename}.pdf`)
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
